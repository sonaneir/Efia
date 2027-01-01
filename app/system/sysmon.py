"""Live memory and processor numbers for the header bar."""
import asyncio
import shutil
import subprocess
import sys
import time

import httpx

from . import osinfo

_cache = {"t": 0, "v": None}


def _nvidia():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None
    flags = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}
    out = subprocess.run([exe, "--query-gpu=memory.used,memory.total,utilization.gpu,name",
                          "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=5, **flags).stdout
    line = out.strip().splitlines()[0] if out.strip() else ""
    if not line:
        return None
    used, total, util, name = [x.strip() for x in line.split(",", 3)]
    return {"used": int(used) << 20, "total": int(total) << 20, "util": int(util), "name": name}


async def _ollama_ps(base):
    try:
        async with httpx.AsyncClient(timeout=2) as c:
            ms = (await c.get(base.rstrip("/").removesuffix("/v1") + "/api/ps")).json().get("models", [])
        return [{"name": m["name"], "size": m.get("size", 0), "vram": m.get("size_vram", 0)} for m in ms]
    except Exception:
        return []


async def snapshot(base_url):
    now = time.time()
    if _cache["v"] and now - _cache["t"] < 1.0:
        return _cache["v"]
    gpu, apple, models = await asyncio.gather(asyncio.to_thread(_safe_gpu), asyncio.to_thread(_apple), _ollama_ps(base_url))
    v = {"ram": osinfo.ram(), "cpu": osinfo.cpu(), "gpu": gpu, "apple": apple, "models": models}
    _cache.update(t=now, v=v)
    return v


def _apple():
    """Macs share one memory between everything: how much of it models may use, and how busy the graphics part is."""
    if not osinfo.APPLE_SILICON:
        return None
    g = osinfo.apple_gpu()
    return {"load": osinfo.apple_gpu_load(), "pressure": osinfo.memory_pressure(), "for_models": int(g["vram_gb"] * 2**30) if g else 0}


def _safe_gpu():
    try:
        return _nvidia() or (osinfo.amd_linux() if sys.platform.startswith("linux") else None)
    except Exception:
        return None
