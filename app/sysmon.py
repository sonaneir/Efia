"""Live RAM / VRAM numbers for the header bar."""
import asyncio
import shutil
import subprocess
import sys
import time

import httpx

_cache = {"t": 0, "v": None}


def ram():
    if sys.platform != "win32":
        return None
    import ctypes

    class MS(ctypes.Structure):
        _fields_ = [("len", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong),
                    ("avail", ctypes.c_ulonglong), ("pt", ctypes.c_ulonglong), ("pa", ctypes.c_ulonglong),
                    ("vt", ctypes.c_ulonglong), ("va", ctypes.c_ulonglong), ("ve", ctypes.c_ulonglong)]
    m = MS()
    m.len = ctypes.sizeof(MS)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return {"used": m.total - m.avail, "total": m.total}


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
    gpu, models = await asyncio.gather(asyncio.to_thread(_safe_gpu), _ollama_ps(base_url))
    v = {"ram": ram(), "gpu": gpu, "models": models}
    _cache.update(t=now, v=v)
    return v


def _safe_gpu():
    try:
        return _nvidia()
    except Exception:
        return None
