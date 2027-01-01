"""Ollama model housekeeping: usage tracking, download/update (pull), delete,
and a daily maintenance pass (auto-update + remove models unused for N days)."""
import asyncio
import json
import os
import time

import httpx

from . import model_traits
from ..config import DATA, load_settings, write_text

_caps: dict[str, list] = {}  # digest -> Ollama capabilities (asking /api/show doesn't load the model)


async def _capabilities(c, base, name, digest):
    if digest not in _caps:
        try:
            r = await c.post(f"{base}/api/show", json={"model": name})
            r.raise_for_status()
            _caps[digest] = r.json().get("capabilities") or []
        except Exception:
            return []
    return _caps[digest]


async def sees_images(model, s):
    """True / False, or None when Ollama doesn't say."""
    async with httpx.AsyncClient(timeout=10) as c:
        caps = await _capabilities(c, _base(s), model, model)
    return "vision" in caps if caps else None


_shape: dict[str, tuple] = {}  # model -> (its size, bytes of memory per token of context)
MIN_CTX = 6144  # the instructions, the tools and a short talk


def ctx_that_fits(want, size, per_token, memory):
    """The context cache lies in the same memory as the model. When both do not fit, macOS starts swapping and everything crawls."""
    room = memory - size - 0.7 * 2**30  # working buffers
    return int(min(want, max(MIN_CTX, room // per_token // 1024 * 1024)))


async def fit_ctx(model, s):
    """Context for this model on this computer: the one from the settings, on a Mac not more than its shared memory can hold."""
    from . import catalog, providers
    want = int(s["num_ctx"])
    if not model or model.startswith(providers.API_PREFIX):
        return want
    hw = await asyncio.to_thread(catalog.hardware)
    if not hw.get("unified"):
        return want
    if model not in _shape:
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                tags = (await c.get(f"{_base(s)}/api/tags")).json().get("models", [])
                info = (await c.post(f"{_base(s)}/api/show", json={"model": model})).json().get("model_info") or {}
            get = lambda k: next((v for n, v in info.items() if n.endswith("." + k) and isinstance(v, (int, float))), 0)  # noqa: E731
            heads = get("attention.head_count") or 1
            width = (get("attention.key_length") + get("attention.value_length")) or 2 * get("embedding_length") / heads
            per = get("block_count") * (get("attention.head_count_kv") or heads) * width * 2  # 16-bit numbers
            size = next(m["size"] for m in tags if m["name"] in (model, model + ":latest"))
            if not per:
                return want
            _shape[model] = size, per
        except Exception:
            return want
    return ctx_that_fits(want, *_shape[model], hw["vram_gb"] * 2**30)


USAGE_FILE = DATA / "model_usage.json"
DAY = 86400

# live state of downloads/updates, read by the UI: {name: {"status", "completed", "total", "error"}}
jobs: dict[str, dict] = {}
_lock = asyncio.Lock()
busy = None  # set by the server: () -> True while a chat is generating


def _base(s):
    return s["base_url"].rstrip("/").removesuffix("/v1")


def _load_usage():
    try:
        return json.loads(USAGE_FILE.read_text("utf-8"))
    except Exception:
        return {"last_used": {}, "last_maintenance": 0, "log": []}


def _save_usage(u):
    write_text(USAGE_FILE, json.dumps(u, ensure_ascii=False, indent=2))


def _log(u, text):
    u.setdefault("log", []).insert(0, {"t": time.time(), "text": text})
    del u["log"][30:]


def mark_used(model):
    u = _load_usage()
    u.setdefault("last_used", {})[model] = time.time()
    _save_usage(u)


async def list_models(s=None):
    s = s or load_settings()
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(f"{_base(s)}/api/tags")
        r.raise_for_status()
        models = r.json().get("models", [])
        caps = {m["name"]: await _capabilities(c, _base(s), m["name"], m.get("digest", m["name"])) for m in models}
    if models and not s.get("model"):
        # no default chosen yet: make the first model the default, so it's always protected
        from ..config import save_settings
        s.update(save_settings({"model": models[0]["name"]}))
    u = _load_usage()
    seen = u.setdefault("last_used", {})
    changed = False
    out = []
    for m in models:
        name = m["name"]
        if name not in seen:  # first time we see it: start its "unused" clock now, never delete instantly
            seen[name] = time.time()
            changed = True
        out.append({
            "name": name,
            "size": m.get("size", 0),
            "modified_at": m.get("modified_at", ""),
            "digest": m.get("digest", "")[:12],
            "params": (m.get("details") or {}).get("parameter_size", ""),
            "quant": (m.get("details") or {}).get("quantization_level", ""),
            "last_used": seen[name],
            "default": name == s.get("model"),
            "job": jobs.get(name),
            "caps": caps.get(name, []), "vision": "vision" in caps[name] if caps.get(name) else None,
            **model_traits.describe(name, caps.get(name), (m.get("details") or {}).get("parameter_size", "")),
        })
    if changed:
        _save_usage(u)
    # the same file under two names (e.g. `ollama cp`): point copies at the original, default first
    first = {}
    for m in sorted(out, key=lambda m: not m["default"]):
        if m["digest"] and m["digest"] in first:
            m["same_as"] = first[m["digest"]]
        else:
            first[m["digest"]] = m["name"]
    return out


async def delete_model(name, s=None):
    s = s or load_settings()
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.request("DELETE", f"{_base(s)}/api/delete", json={"model": name})
        if r.status_code >= 400:
            raise RuntimeError(r.text)
    u = _load_usage()
    u.get("last_used", {}).pop(name, None)
    _save_usage(u)


async def pull_model(name, s=None):
    """Download a new model or update an existing one. Progress goes to jobs[name]."""
    s = s or load_settings()
    if jobs.get(name, {}).get("status") in ("pulling", "queued"):
        return
    jobs[name] = {"status": "queued", "completed": 0, "total": 0, "error": None}
    async with _lock:  # one download at a time
        job = jobs[name]
        job["status"] = "pulling"
        before = await _digest(name, s)
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(None, connect=10)) as c:
                async with c.stream("POST", f"{_base(s)}/api/pull", json={"model": name, "stream": True}) as r:
                    if r.status_code >= 400:
                        raise RuntimeError((await r.aread()).decode("utf-8", "replace"))
                    async for line in r.aiter_lines():
                        if not line.strip():
                            continue
                        d = json.loads(line)
                        if d.get("error"):
                            raise RuntimeError(d["error"])
                        job["phase"] = d.get("status", "")
                        if d.get("total"):
                            job["total"], job["completed"] = d["total"], d.get("completed", 0)
            after = await _digest(name, s)
            if not before:  # only what Efia downloaded may be deleted by Efia later
                u = _load_usage()
                u["ours"] = sorted(set(u.get("ours") or []) | {name})
                _save_usage(u)
            job["status"] = "updated" if before and after != before else ("downloaded" if not before else "up_to_date")
        except Exception as e:
            msg = str(e)
            # models built locally (ollama create / imported GGUF) have no registry to update from
            if "file does not exist" in msg or "manifest" in msg.lower():
                job["status"], job["error"] = "local", "локальная модель — обновлять неоткуда"
            else:
                job["status"], job["error"] = "error", msg[:300]
        job["finished"] = time.time()
        return job["status"]


async def _digest(name, s):
    try:
        for m in await list_models(s):
            if m["name"] == name:
                return m["digest"]
    except Exception:
        pass
    return None


async def maintenance(force=False):
    """Once a day: update models (if enabled) and delete models unused for N days (if enabled).
    The default model is never deleted."""
    s = load_settings()
    u = _load_usage()
    if not force:
        if not u.get("last_maintenance"):  # first run: start the 24h clock, don't download right away
            u["last_maintenance"] = time.time()
            _save_usage(u)
            return
        if time.time() - u["last_maintenance"] < DAY:
            return
        if busy and busy():  # a chat is generating: don't compete with it for GPU/disk
            return
    u["last_maintenance"] = time.time()
    _save_usage(u)
    try:
        models = await list_models(s)
    except Exception:
        return  # Ollama not running: try again next hour

    u = _load_usage()
    if "ours" not in u:  # made by a version that did not write down what it downloaded
        u["ours"] = []
        _save_usage(u)
    days = int(s.get("auto_delete_days") or 0)
    # safety: without a chosen default we don't know what to keep, so nothing is deleted
    if days > 0 and s.get("model"):
        remaining = len(models)
        ours = set(u["ours"])
        for m in models:
            if m["name"] == s.get("model") or m["name"] not in ours:  # the others belong to the user's other programs
                continue
            if remaining <= 1:
                break  # never remove the last model
            idle = (time.time() - m["last_used"]) / DAY
            if idle >= days:
                try:
                    await delete_model(m["name"], s)
                    remaining -= 1
                    u = _load_usage()
                    _log(u, f"Удалена {m['name']}: не использовалась {int(idle)} дн.")
                    _save_usage(u)
                except Exception as e:
                    u = _load_usage()
                    _log(u, f"Не удалось удалить {m['name']}: {e}")
                    _save_usage(u)

    if s.get("auto_update_models"):
        for m in await list_models(s):
            status = await pull_model(m["name"], s)
            if status == "updated":
                u = _load_usage()
                _log(u, f"Обновлена {m['name']}")
                _save_usage(u)


async def maintenance_loop():
    if os.environ.get("ORIN_NO_MAINTENANCE"):  # for tests
        return
    await asyncio.sleep(60)  # let the app start (and Ollama wake up) first
    while True:
        try:
            await maintenance()
        except Exception as e:
            print(f"model maintenance: {e}")
        await asyncio.sleep(3600)


def recent_log():
    return _load_usage().get("log", [])[:10]


# ---------------------------------------------------------------- memory: one model in RAM/VRAM at a time
session_models = set()  # local models Efia loaded in this run (others belong to other apps: never touched)


async def loaded(s=None):
    s = s or load_settings()
    async with httpx.AsyncClient(timeout=3) as c:
        return [m["name"] for m in (await c.get(f"{_base(s)}/api/ps")).json().get("models", [])]


async def unload(names, s=None):
    s = s or load_settings()
    async with httpx.AsyncClient(timeout=10) as c:
        for n in names:
            try:
                await c.post(f"{_base(s)}/api/generate", json={"model": n, "keep_alive": 0})
            except Exception:
                pass


async def activate(model, preload=True, s=None):
    """Switching chats/models: free what Efia loaded for other models, then warm up this one."""
    s = s or load_settings()
    from .providers import API_PREFIX
    if not model or model.startswith(API_PREFIX):
        others = list(session_models)
    else:
        others = [n for n in session_models if n != model]
    try:
        now = await loaded(s)
    except Exception:
        return {"ok": False}
    drop = [n for n in now if n in others]
    if drop:
        await unload(drop, s)
    session_models.difference_update(others)
    if preload and model and not model.startswith(API_PREFIX) and model not in now:
        session_models.add(model)
        asyncio.create_task(_warm(model, s))
    return {"ok": True, "unloaded": drop}


opening = None  # set by the server: (chat or None, settings) -> (messages, tools), everything that goes before the next question


async def _warm(model, s, chat=None):
    """Loads the model and lets it read what goes before the question: the answer then starts sooner."""
    s = {**s, "model": model, "num_ctx": await fit_ctx(model, s)}
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(600, connect=5)) as c:
            if not opening:
                await c.post(f"{_base(s)}/api/generate", json={"model": model, "options": {"num_ctx": s["num_ctx"]}})
                return
            msgs, tools = opening(chat, s)
            body = {"model": model, "messages": msgs + [{"role": "user", "content": "."}], "stream": False, "think": False,
                    "options": {"num_ctx": s["num_ctx"], "num_predict": 1}, **({"tools": tools} if tools else {})}
            r = await c.post(f"{_base(s)}/api/chat", json=body)
            if r.status_code >= 400 and "think" in r.text.lower():
                body.pop("think")
                await c.post(f"{_base(s)}/api/chat", json=body)
    except Exception:
        pass


async def reread(chat, s):
    """Naming the chat pushed it out of the model's cache. A slow computer would read it all again before the next answer: do it now."""
    from . import catalog
    if catalog.hardware().get("unified"):
        await _warm(s["model"], s, chat)


async def unload_session():
    """Efia is closing: give the memory back."""
    if session_models:
        try:
            now = await loaded()
            await unload([n for n in now if n in session_models])
        except Exception:
            pass
