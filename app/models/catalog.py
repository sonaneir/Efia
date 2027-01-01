"""Catalog of fresh uncensored models, built live from Hugging Face.

Every day it looks for GGUF models tagged abliterated / uncensored / heretic,
keeps the trending recent ones (one per base model), picks a quantization that fits
this PC's video memory, and offers them as `hf.co/<repo>:<quant>` for Ollama to pull.
"""
import asyncio
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone

import httpx

from . import engine, model_traits
from ..system import osinfo
from ..config import DATA

FILE = DATA / "catalog.json"
HF = "https://huggingface.co/api"
SEARCHES = ("abliterated", "uncensored", "heretic")
# the trending ones are mostly huge: a computer with little memory also needs the small ones
SMALL_SEARCHES = ("abliterated 4B", "uncensored 4B", "heretic 4B", "abliterated 8B", "uncensored 8B", "abliterated 2B")
MAX_AGE_DAYS = 180
FIELDS = ["gguf", "createdAt", "pipeline_tag", "tags", "downloads", "likes", "trendingScore"]
SHARD = re.compile(r"-\d{5}-of-\d{5}", re.I)
QUANT = re.compile(r"((?:UD-)?(?:IQ\d_[A-Z]+|Q\d_K_[A-Z]+|Q\d_K|Q\d_\d|BF16|F16))", re.I)
# best quality first; Q4_K_M is the usual sweet spot, larger ones only if they fit easily
QUALITY = ["Q5_K_M", "Q4_K_M", "UD-Q4_K_XL", "Q4_K_S", "IQ4_XS", "IQ4_NL", "UD-Q3_K_XL",
           "Q3_K_L", "Q3_K_M", "IQ3_M", "IQ3_XXS", "Q3_K_S"]

_hw = None
_building = None


def hardware():
    """{'vram_gb', 'ram_gb', 'gpu', 'unified'} — cached."""
    global _hw
    if _hw:
        return _hw
    vram, gpu = 0.0, ""
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=5,
                             creationflags=0x08000000 if sys.platform == "win32" else 0).stdout
        first = out.strip().splitlines()[0]
        gpu, mb = [x.strip() for x in first.rsplit(",", 1)]
        vram = int(mb) / 1024
    except Exception:
        pass
    apple = None if vram else osinfo.apple_gpu()
    if apple:
        vram, gpu = apple["vram_gb"], apple["name"]
    amd = osinfo.amd_linux() if not vram and not apple and sys.platform.startswith("linux") else None
    if amd:
        vram, gpu = amd["total"] / 2**30, amd["name"]
    mem = osinfo.ram()
    ram = mem["total"] / 2**30 if mem else 0.0
    _hw = {"vram_gb": round(vram, 1), "ram_gb": round(ram, 1), "gpu": gpu,
           "unified": bool(apple)}  # unified: video memory IS the RAM (Apple Silicon)
    return _hw


def _base_of(m):
    n = m["id"].split("/")[-1]
    for t in m.get("tags", []):
        if t.startswith("base_model:") and t.count(":") == 1:
            n = t.split(":", 1)[1].split("/")[-1]
            break
    n = re.sub(r"(?i)^huihui-", "", n.lower())
    return re.sub(r"[-_.](abliterated|uncensored|heretic|gguf|ud|gsq|rco|instruct|v\d+)(?=$|[-_.])", "", n)


AUX = re.compile(r"(^|[/_-])(mtp|draft|dflash|eagle|mmproj|lora|imatrix|repair)([-_.]|$)", re.I)
# rough bytes per parameter for a quant level, to throw out mislabeled/odd files
BPP = [("Q8", 1.07), ("Q6", .82), ("Q5", .71), ("IQ4", .55), ("Q4", .6), ("IQ3", .45), ("Q3", .5), ("IQ2", .33), ("Q2", .38)]


def _plausible(q, size, params_b):
    if not params_b:
        return True
    per = next((v for k, v in BPP if k in q), None)
    if not per:
        return True
    return size / (params_b * 1e9 * per) >= 0.6  # only weeds out drafts/adapters; real files can be bigger (vision, MTP)


def _budget(hw):
    """Bytes for a model: (fully in video memory, with a part in RAM). Some memory is left for the context cache."""
    gpu = max(hw["vram_gb"] - (1.0 if hw["vram_gb"] < 8 else 1.5), 0) * 2**30
    return gpu, gpu + (0 if hw.get("unified") else hw["ram_gb"] * 0.5 * 2**30)


def _too_big(name, hw):
    """True when even the smallest file of this model cannot fit."""
    params = model_traits._billions(name)[0]
    return bool(params and params * 0.45e9 > _budget(hw)[1])


def pick_quant(files, hw, params_b=None):
    """files: [(path, size)] of single-file GGUFs. Returns (quant, size_bytes, fit) or None."""
    by_q = {}
    for path, size in files:
        fname = path.split("/")[-1]
        m = QUANT.search(fname)
        if m and not AUX.search(fname):
            q = m.group(1).upper()
            if not _plausible(q, size, params_b):
                continue
            if q not in by_q or "/" not in path:  # prefer files in the repo root
                by_q[q] = size
    budget, spill = _budget(hw)
    ranked = [q for q in QUALITY if q in by_q]
    for q in ranked:  # best quality that fits fully in video memory
        if q != "Q5_K_M" or by_q[q] < budget * 0.8:
            if by_q[q] <= budget:
                return q, by_q[q], "gpu"
    for q in ("Q4_K_M", "Q4_K_S", "IQ4_XS", "Q3_K_M", "IQ3_XXS"):  # runs, partly on CPU
        if q in by_q and by_q[q] <= spill:
            return q, by_q[q], "partial"
    return None


async def _search(c, term):
    r = await c.get(f"{HF}/models", params={"search": term, "filter": "gguf", "sort": "trendingScore",
                                            "direction": -1, "limit": 40, "expand[]": FIELDS})
    r.raise_for_status()
    return r.json()


async def build():
    hw = hardware()
    from ..chat.builtin_tools import proxy_of, tor_wait
    from ..config import load_settings
    s = load_settings()
    if err := await tor_wait(s):  # built-in Tor may still be connecting right after start
        raise RuntimeError(err)
    for attempt in range(4):  # through Tor: on 429 (busy exit node) retry on a new circuit
        proxy = proxy_of(s)
        c = httpx.AsyncClient(timeout=40 if proxy else 20, headers={"User-Agent": "Efia"},
                              proxy=proxy, trust_env=not proxy)
        results = []
        for t in SEARCHES + (SMALL_SEARCHES if _budget(hw)[1] < 9 * 2**30 else ()):  # one by one: gentler on rate limits
            try:
                results.append(await _search(c, t))
            except Exception as e:
                results.append(e)
                if "429" in str(e):
                    break
        errs = [r for r in results if isinstance(r, Exception)]
        if not errs or not proxy or attempt == 3 or len(errs) < len(results) and "429" not in str(errs[-1]):
            break
        await c.aclose()
    try:
        if len(errs) == len(results):  # nothing reached Hugging Face: keep the old list, say why
            raise RuntimeError(f"Hugging Face недоступен ({type(errs[0]).__name__}: {errs[0]})"[:300])
        cands, now = {}, datetime.now(timezone.utc)
        runnable = await engine.formats(await engine.latest(s), s)  # None when unknown: then nothing is hidden
        for res in results:
            if isinstance(res, Exception):
                continue
            for m in res:
                if m.get("pipeline_tag") not in (None, "text-generation", "image-text-to-text"):
                    continue
                try:
                    age = (now - datetime.fromisoformat(m["createdAt"].replace("Z", "+00:00"))).days
                except Exception:
                    continue
                if age > MAX_AGE_DAYS or _too_big(m["id"], hw):
                    continue
                arch = (m.get("gguf") or {}).get("architecture") or ""
                m["_arch"] = "" if arch == "clip" else arch  # "clip" is the picture part, not the model itself
                if runnable and m["_arch"] and m["_arch"] not in runnable:
                    continue  # no released Ollama can start it yet
                m["_base"] = _base_of(m)
                cands[m["id"]] = m
        # up to 6 repos per base model: the most trending one may only have split/odd files
        ranked = sorted(cands.values(), key=lambda m: -m.get("trendingScore", 0))
        bases = list(dict.fromkeys(m["_base"] for m in ranked))[:14]  # the 14 hottest base models
        per_base, top = {}, []
        for m in ranked:
            if m["_base"] in bases and per_base.get(m["_base"], 0) < 6:
                per_base[m["_base"]] = per_base.get(m["_base"], 0) + 1
                top.append(m)

        sem = asyncio.Semaphore(3 if proxy else 6)

        async def detail(m):
            async with sem:
                r = None
                for attempt in range(3 if proxy else 1):
                    try:
                        if attempt == 0:
                            r = await c.get(f"{HF}/models/{m['id']}/tree/main", params={"recursive": "true"})
                        else:  # rate-limited exit node: same request on a fresh Tor circuit
                            async with httpx.AsyncClient(timeout=40, headers={"User-Agent": "Efia"},
                                                         proxy=proxy_of(s), trust_env=False) as c2:
                                r = await c2.get(f"{HF}/models/{m['id']}/tree/main", params={"recursive": "true"})
                        r.raise_for_status()
                        break
                    except Exception:
                        r = None
                if r is None:
                    return None
            # root files only: for `hf.co/<repo>:<quant>` Ollama looks there, and nested ones are often experiments
            files = [(f["path"], f.get("size", 0)) for f in r.json()
                     if f.get("type") == "file" and f["path"].lower().endswith(".gguf") and "/" not in f["path"]
                     and "mmproj" not in f["path"].lower() and not SHARD.search(f["path"])]
            pick = pick_quant(files, hw, model_traits._billions(m["id"])[0])
            if not pick:
                return None
            q, size, fit = pick
            total, active = model_traits._billions(m["id"])
            if fit == "partial" and active and active <= 12:
                fit = "moe"  # only a few experts are active per token: runs fine half on the CPU
            d = model_traits.describe(m["id"], hf_tags=m.get("tags"), pipeline=m.get("pipeline_tag") or "")
            if "видит картинки" in d["tags"] and not any("mmproj" in f["path"].lower() for f in r.json()):
                d["tags"].remove("видит картинки")  # the original sees images, but this repo has no file for that
            if "без цензуры" not in d["tags"]:
                d["tags"].insert(0, "без цензуры")
            return {"repo": m["id"], "base": m["_base"], "pull": f"hf.co/{m['id']}:{q}", "quant": q, "size": size, "fit": fit, "arch": m["_arch"],
                    "created": m["createdAt"][:10], "downloads": m.get("downloads", 0), "likes": m.get("likes", 0),
                    "trending": m.get("trendingScore", 0), **d}

        found = [x for x in await asyncio.gather(*[detail(m) for m in top]) if x]
    finally:
        await c.aclose()
    items, bases = [], set()
    for x in sorted(found, key=lambda x: -x["trending"]):  # one per base model: the most trending that works
        if x["base"] not in bases:
            bases.add(x["base"]); items.append(x)
    # fits the GPU first; tiny models (<6B) after the capable ones; then by popularity
    items.sort(key=lambda x: (x["fit"] == "partial", (model_traits._billions(x["repo"])[0] or 99) < 6, -x["trending"]))
    data = _load()
    if not items and data.get("items"):
        raise RuntimeError("Hugging Face не ответил на запросы о файлах моделей — показан прошлый список")
    data.update({"fetched": time.time(), "items": items[:10], "hw": hw})
    _save(data)
    return data


def _load():
    try:
        return json.loads(FILE.read_text("utf-8"))
    except Exception:
        return {"fetched": 0, "items": [], "seen": [], "last_notice": 0}


def _save(d):
    FILE.write_text(json.dumps(d, ensure_ascii=False, indent=2), "utf-8")


async def get(force=False):
    """Cached for a day; rebuilt in the background-safe way (one build at a time)."""
    global _building
    d = _load()
    age = time.time() - d.get("fetched", 0)
    if force or age > 86400 or (not d.get("items") and age > 600) or any("arch" not in x for x in d.get("items", [])):  # an empty list is retried soon
        if _building is None or _building.done():
            _building = asyncio.create_task(build())
        try:
            d = await asyncio.shield(_building)
        except Exception as e:
            d = {**_load(), "error": f"{type(e).__name__}: {e}"}
    return d


def _installed_repo(names, repo):
    r = repo.lower()
    return any(n.lower().startswith(f"hf.co/{r}:") or n.lower() == f"hf.co/{r}" for n in names)


async def suggestions(installed, force=False):
    d = await get(force)
    here = await engine.formats(await engine.installed())
    items = [{**x, "old_ollama": bool(here and x.get("arch") and x["arch"] not in here), "installed": _installed_repo(installed, x["repo"]),
              "new": x["repo"] not in d.get("seen", [])} for x in d.get("items", [])]
    return {"items": items, "hw": d.get("hw") or hardware(), "fetched": d.get("fetched", 0), "error": d.get("error")}


async def notice(installed, every_days=3):
    """New models worth telling the user about, at most once every few days."""
    d = _load()
    if time.time() - d.get("last_notice", 0) < every_days * 86400:
        return []
    s = await suggestions(installed)
    return [x for x in s["items"] if x["new"] and not x["installed"] and x["fit"] != "partial" and not x["old_ollama"]][:3]


def mark_seen():
    d = _load()
    d["seen"] = sorted(set(d.get("seen", [])) | {x["repo"] for x in d.get("items", [])})
    d["last_notice"] = time.time()
    _save(d)
