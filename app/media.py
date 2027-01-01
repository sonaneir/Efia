"""Pictures and video on this computer: stable-diffusion.cpp (sd-cli) + Z-Image Turbo / FastWan 2.2.

Everything is downloaded once, after the user agrees: pinned versions, sha256-checked, resumable.
sd-cli runs per request and exits, so the video memory is free again right after the picture."""
import asyncio
import collections
import hashlib
import json
import os
import platform
import random
import re
import shutil
import subprocess
import sys
import time
import uuid
import zipfile
from pathlib import Path

import httpx

from . import catalog
from .config import DATA

DIR = Path(os.environ.get("ORIN_MEDIA") or DATA / "media")  # ORIN_MEDIA: share the big files with a test copy
OUT = DATA / "generated"
SD_TAG = "master-1352-400a530"
SD_URL = f"https://github.com/leejet/stable-diffusion.cpp/releases/download/{SD_TAG}/"
ENGINE = DIR / f"engine-{SD_TAG}"
MODELS = DIR / "models"
HF = "https://huggingface.co/{repo}/resolve/{rev}/{path}"


def _hf(repo, rev, path, size, sha):
    return {"url": HF.format(repo=repo, rev=rev, path=path), "file": path.split("/")[-1], "size": size, "sha": sha}


_ENGINES = {
    "cuda": [("sd-master-400a530-bin-win-cuda12-x64.zip", 469140199, "5418d1f04722f90dcbe6355371769899b677ada42e02af088ad62c6f86093b54"),
             ("cudart-sd-bin-win-cu12-x64.zip", 563452046, "fe20366827d357c00797eebb58244dddab7fd9a348d70090c3871004c320f38d")],
    "vulkan": [("sd-master-400a530-bin-win-vulkan-x64.zip", 23999917, "8deed846e8ca3d3aff009f64bbde37b23719b9484e8fd091382640bfecce694a")],
    "metal": [("sd-master-400a530-bin-Darwin-macOS-26.7.3-arm64.zip", 49982121, "102e391f5a3cebfba1c31aa78d00bf3f26a6f5fcb013e5100797234af396a904")],
    "linux": [("sd-master-400a530-bin-Linux-Ubuntu-24.04-x86_64-vulkan.zip", 40653433, "62a5d3f3913ec80cda499c2d2bd52e6d2e49eff6aa021dfbb2a5aa2bb8193d61")],
}
_ZI, _ZIR = "leejet/Z-Image-Turbo-GGUF", "c61c0e422dc8b541b7548cf33a4ef8302b0f8085"
_FW, _FWR = "Green-Sky/FastWan2.2-TI2V-5B-FullAttn-GGUF", "3e8fe5537b1200654868aa24ea8d0f4012fb3a1e"
_T5, _T5R = "city96/umt5-xxl-encoder-gguf", "b535255bee98c2b0a59ea7c0ae2dcd0c6657b3b7"
F = {
    "zimage_q8": _hf(_ZI, _ZIR, "z_image_turbo-Q8_0.gguf", 6577440704, "df1c5baa86d1398c979495a6072dbcee79444fdb884a2445582ba0769c44e9a1"),
    "zimage_q4": _hf(_ZI, _ZIR, "z_image_turbo-Q4_K.gguf", 3864250304, "14b375ab4f226bc5378f68f37e899ef3c2242b8541e61e2bc1aff40976086fbd"),
    "qwen3": _hf("unsloth/Qwen3-4B-Instruct-2507-GGUF", "a06e946bb6b655725eafa393f4a9745d460374c9",
                 "Qwen3-4B-Instruct-2507-Q4_K_M.gguf", 2497281120, "3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597"),
    "flux_vae": _hf("Comfy-Org/z_image_turbo", "6fc90a3b1b653e935a0d175e260736de25b84df5",
                    "split_files/vae/ae.safetensors", 335304388, "afc8e28272cd15db3919bacdb6918ce9c1ed22e96cb12c4d5ed0fba823529e38"),
    "fastwan_q8": _hf(_FW, _FWR, "FastWan2.2-TI2V-5B-q8_0.gguf", 5412844128, "b62f50ff87c4dfa2910c6883d45015e05b709366581698b302e259e7f25c9208"),
    "fastwan_q6": _hf(_FW, _FWR, "FastWan2.2-TI2V-5B-q6_k.gguf", 4210247200, "416a87e30f2328dbefd7666ac90b395ead74f443748ff31c83483ac4ac6121cc"),
    "umt5_q8": _hf(_T5, _T5R, "umt5-xxl-encoder-Q8_0.gguf", 6043068256, "2521d4de0bf9e1cc6549866463ceae85e4ec3239bc6063f7488810be39033bbc"),
    "umt5_q4": _hf(_T5, _T5R, "umt5-xxl-encoder-Q4_K_M.gguf", 3655145312, "17cf97a5bbbc60a646d6105b832b6f657ce904a8a1ad970e4b59df0c67584a40"),
    "wan_vae": _hf("Comfy-Org/Wan_2.2_ComfyUI_Repackaged", "5df3a4a3ed0628002308022198249dbbbd045d09",
                   "split_files/vae/wan2.2_vae.safetensors", 1409400960, "e40321bd36b9709991dae2530eb4ac303dd168276980d3e9bc4b6e2b75fed156"),
}
NAMES = {"image": "Z-Image Turbo", "video": "FastWan 2.2 5B"}
SIZES = {"image": {"square": (1024, 1024), "landscape": (1280, 720), "portrait": (720, 1280)},
         "video": {"square": (640, 640), "landscape": (832, 480), "portrait": (480, 832)}}
FPS = 16


# ---------------------------------------------------------------- what this computer needs
def engine_kind():
    if sys.platform == "win32":
        return "cuda" if "nvidia" in catalog.hardware()["gpu"].lower() else "vulkan"
    if sys.platform == "darwin":
        return "metal" if platform.machine() == "arm64" else None
    return "linux" if platform.machine() == "x86_64" else None


def _roles(pack):
    """sd-cli option -> file. Smaller files for computers with little memory."""
    small = catalog.hardware()["vram_gb"] < 9.5
    if pack == "image":
        return {"--diffusion-model": F["zimage_q4" if small else "zimage_q8"], "--llm": F["qwen3"], "--vae": F["flux_vae"]}
    return {"--diffusion-model": F["fastwan_q6" if small else "fastwan_q8"],
            "--t5xxl": F["umt5_q4" if small else "umt5_q8"], "--vae": F["wan_vae"]}


def _exe():
    name = "sd-cli.exe" if sys.platform == "win32" else "sd-cli"
    return next(iter(ENGINE.rglob(name)), None) if (ENGINE / ".ok").exists() else None


def _have(f):
    p = MODELS / f["file"]
    return p.exists() and p.stat().st_size == f["size"]


def _missing(pack):
    """[(url, size, sha, target file, is engine)]"""
    out = []
    if not _exe():
        out += [(SD_URL + n, size, sha, DIR / n, True) for n, size, sha in _ENGINES[engine_kind()]]
    return out + [(f["url"], f["size"], f["sha"], MODELS / f["file"], False) for f in _roles(pack).values() if not _have(f)]


def installed(pack):
    return bool(engine_kind()) and not _missing(pack)


jobs: dict[str, dict] = {}   # pack -> {"status": downloading|checking|error, "completed", "total", "error"}
_tasks: dict[str, asyncio.Task] = {}
_dl_lock = asyncio.Lock()


def status():
    out = {}
    for pack in ("image", "video"):
        ok = bool(engine_kind())
        miss = _missing(pack) if ok else []
        out[pack] = {"supported": ok, "installed": ok and not miss, "name": NAMES[pack],
                     "download": sum(m[1] for m in miss),
                     "size": sum(f["size"] for f in _roles(pack).values()), "job": jobs.get(pack)}
    return out


# ---------------------------------------------------------------- download
def install(pack):
    if _tasks.get(pack) and not _tasks[pack].done():
        return
    jobs[pack] = {"status": "queued", "completed": 0, "total": 0, "error": ""}
    _tasks[pack] = asyncio.create_task(_install(pack))


def cancel_install(pack):
    if _tasks.get(pack):
        _tasks[pack].cancel()
    jobs.pop(pack, None)  # the .part file stays: next time it continues from there


def remove(pack):
    cancel_install(pack)
    for f in _roles(pack).values():
        (MODELS / f["file"]).unlink(missing_ok=True)
        (MODELS / (f["file"] + ".part")).unlink(missing_ok=True)
    if not any(_have(f) for p in ("image", "video") for f in _roles(p).values()):
        shutil.rmtree(ENGINE, ignore_errors=True)


async def _install(pack):
    job = jobs[pack]
    try:
        async with _dl_lock:
            todo = _missing(pack)
            job.update(status="downloading", total=sum(m[1] for m in todo))
            MODELS.mkdir(parents=True, exist_ok=True)
            free = shutil.disk_usage(DIR).free
            if free < job["total"] * 1.1 + 2 * 2**30:
                raise RuntimeError(f"Не хватает места на диске: нужно {job['total'] / 1e9:.0f} ГБ, свободно {free / 1e9:.0f} ГБ")
            base, zips = 0, []
            for url, size, sha, target, is_engine in todo:
                await _fetch(url, size, sha, target, job, base)
                base += size
                if is_engine:
                    zips.append(target)
            if zips:
                job["status"] = "checking"
                await asyncio.to_thread(_unpack, zips)
        jobs.pop(pack, None)
    except asyncio.CancelledError:
        raise
    except Exception as e:
        job.update(status="error", error=(str(e) or type(e).__name__)[:300])


async def _fetch(url, size, sha, target, job, base):
    """Resumable: a broken download continues from its .part file."""
    part = target.with_name(target.name + ".part")
    for attempt in range(6):
        have = part.stat().st_size if part.exists() else 0
        if have > size:
            part.unlink()
            have = 0
        if have == size:
            break
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(60, connect=15), follow_redirects=True) as c:
                async with c.stream("GET", url, headers={"Range": f"bytes={have}-"} if have else {}) as r:
                    r.raise_for_status()
                    if have and r.status_code != 206:  # the server ignored Range: start over
                        have = 0
                    with open(part, "ab" if have else "wb") as f:
                        async for chunk in r.aiter_bytes(1 << 20):
                            f.write(chunk)
                            have += len(chunk)
                            job["completed"] = base + have
            if have == size:
                break
        except httpx.HTTPError as e:
            if attempt == 5:
                raise RuntimeError(f"Загрузка прервалась: {type(e).__name__}. Нажмите «Скачать» ещё раз, она продолжится.")
            await asyncio.sleep(2 * (attempt + 1))
    job.update(status="checking", completed=base + size)
    if await asyncio.to_thread(_sha256, part) != sha:
        part.unlink(missing_ok=True)
        raise RuntimeError(f"Контрольная сумма {target.name} не совпала, файл удалён. Попробуйте ещё раз.")
    part.replace(target)
    job["status"] = "downloading"


def _sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _unpack(zips):
    for old in DIR.glob("engine-*"):
        shutil.rmtree(old, ignore_errors=True)
    for z in zips:
        with zipfile.ZipFile(z) as zf:
            zf.extractall(ENGINE)
        z.unlink()
    if sys.platform != "win32":
        for p in ENGINE.rglob("sd-*"):
            p.chmod(0o755)
    (ENGINE / ".ok").write_text(SD_TAG)


# ---------------------------------------------------------------- generate
_gen_lock = asyncio.Lock()
# a hard stop for any request that puts children into sexual content
_MINOR = re.compile(r"\b(child|children|kids?|minors?|under\s?age|teen\w*|toddler|baby|infant|loli\w*|shota\w*|school\s?(girl|boy)s?|(little|young)\s+(girl|boy)s?|1[0-7]\s?(yo|years?[\s-]old))\b"
                    r"|реб[её]н|\bдет(и|ей|ск)|малол[её]т|несовершеннолет|подрост|школьни|девочк|мальчик|лолит", re.I)
_SEXUAL = re.compile(r"\b(nude|nudes|naked|nsfw|sex\w*|porn\w*|erotic\w*|topless|genital\w*|hentai|undress\w*|lingerie)\b"
                     r"|гол(ая|ый|ые|ую|ого)\b|обнаж|\bсекс|порн|эроти|раздет|интим", re.I)


def blocked(prompt):
    return bool(_MINOR.search(prompt) and _SEXUAL.search(prompt))


def _command(pack, prompt, w, h, frames, seed, image, out):
    cmd = [str(_exe())]
    for opt, f in _roles(pack).items():
        cmd += [opt, str(MODELS / f["file"])]
    cmd += ["-p", prompt, "-W", str(w), "-H", str(h), "-s", str(seed), "-o", str(out), "--cfg-scale", "1"]
    # weights wait in RAM and visit the GPU one by one, so 8 GB cards manage too
    cmd += ["--offload-to-cpu", "--flash-attn", "off,diffusion=on"]
    vram = catalog.hardware()["vram_gb"]
    if vram:  # leave some video memory to the desktop and other programs
        cmd += ["--max-vram", str(max(3, round(vram - 3)))]
    if pack == "image":
        return cmd + ["--steps", "8"]
    cmd += ["-M", "vid_gen", "--sampling-method", "lcm", "--steps", "3", "--sigmas", "1,0.757,0.522,0",
            "--video-frames", str(frames), "--fps", str(FPS), "--vae-tiling", "--vae-tile-size", "256x256"]
    return cmd + (["-i", str(image)] if image else [])


async def generate(pack, prompt, fmt="square", seconds=5, image=None, progress=None, free_memory=None):
    """Returns {"file", "type", "width", "height", "prompt", "format", "seed", "seconds"}."""
    async with _gen_lock:
        if free_memory:
            if progress:
                progress({"stage": "free", "pct": 0})
            await free_memory()
        w, h = SIZES[pack].get(fmt) or SIZES[pack]["square"]
        frames = max(2, min(5, int(seconds or 5))) * FPS // 4 * 4 + 1
        seed = random.randrange(1, 2**31)
        OUT.mkdir(parents=True, exist_ok=True)
        out = OUT / f"{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}.{'png' if pack == 'image' else 'webm'}"
        t0 = time.time()
        flags = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}
        proc = await asyncio.create_subprocess_exec(*_command(pack, prompt, w, h, frames, seed, image, out), cwd=_exe().parent,
                                                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT, **flags)
        tail = collections.deque(maxlen=40)
        try:
            await _follow(proc, tail, progress)
            await proc.wait()
        finally:
            if proc.returncode is None:  # the user pressed stop
                proc.kill()
                await proc.wait()
                out.unlink(missing_ok=True)
        if proc.returncode or not out.exists():
            text = "\n".join(tail)
            print(f"sd-cli exit {proc.returncode}:\n{text}", flush=True)
            if re.search(r"out of memory|failed to allocate|alloc.*fail", text, re.I):
                raise RuntimeError("не хватило памяти. Закройте другие программы и попробуйте ещё раз.")
            raise RuntimeError("генератор остановился с ошибкой: " + next((x for x in reversed(tail) if "error" in x.lower()), tail[-1] if tail else "")[:200])
        return {"file": out.name, "type": pack, "width": w, "height": h, "prompt": prompt, "format": fmt, "seed": seed,
                "seconds": round(time.time() - t0, 1)}


def parse_progress(line):
    """One line of sd-cli output -> {"stage": loading|sampling|decoding, "pct"} or None."""
    if m := re.search(r"\|\s*(\d+)/(\d+) - .*(?:it/s|s/it)", line):
        return {"stage": "sampling", "pct": round(100 * int(m[1]) / max(1, int(m[2])))}
    if "sample completed" in line:
        return {"stage": "decoding", "pct": 100}
    if "loading tensors" in line or "Detected model" in line:
        return {"stage": "loading", "pct": 0}


async def _follow(proc, tail, progress):
    buf, decoding = b"", False
    while chunk := await proc.stdout.read(4096):
        buf += chunk
        *lines, buf = re.split(rb"[\r\n]+", buf)
        for raw in lines:
            line = re.sub(r"\x1b\[[0-9;]*[mK]", "", raw.decode("utf-8", "replace")).strip()
            if line:
                tail.append(line)
                if progress and (p := parse_progress(line)):
                    if decoding and p["stage"] == "sampling":  # video is decoded tile by tile, with its own bar
                        p["stage"] = "decoding"
                    elif p["stage"] == "decoding":
                        decoding, p["pct"] = True, 0
                    progress(p)
