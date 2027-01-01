"""Memory and GPU facts that are read differently on Windows, macOS and Linux."""
import platform
import re
import subprocess
import sys

APPLE_SILICON = sys.platform == "darwin" and platform.machine() == "arm64"


def _out(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=5).stdout.strip()


def _ram_windows():
    import ctypes

    class MS(ctypes.Structure):
        _fields_ = [("len", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong),
                    ("avail", ctypes.c_ulonglong), ("pt", ctypes.c_ulonglong), ("pa", ctypes.c_ulonglong),
                    ("vt", ctypes.c_ulonglong), ("va", ctypes.c_ulonglong), ("ve", ctypes.c_ulonglong)]
    m = MS()
    m.len = ctypes.sizeof(MS)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return {"used": m.total - m.avail, "total": m.total}


def parse_vm_stat(text, total):
    """Same idea of "used" as Activity Monitor: app memory + wired + compressed."""
    page = int(re.search(r"page size of (\d+)", text).group(1))
    n = {k.strip().strip('"').lower(): int(v) for k, v in re.findall(r"^(.+?):\s+(\d+)\.?$", text, re.M)}
    pages = (n.get("anonymous pages", 0) - n.get("pages purgeable", 0)
             + n.get("pages wired down", 0) + n.get("pages occupied by compressor", 0))
    return {"used": max(0, min(pages * page, total)), "total": total}


def _ram_linux():
    with open("/proc/meminfo") as f:
        n = {k: int(v.split()[0]) << 10 for k, v in (line.split(":", 1) for line in f)}
    return {"used": n["MemTotal"] - n["MemAvailable"], "total": n["MemTotal"]}


def ram():
    """{'used', 'total'} in bytes, or None."""
    try:
        if sys.platform == "win32":
            return _ram_windows()
        if sys.platform == "darwin":
            return parse_vm_stat(_out("vm_stat"), int(_out("sysctl", "-n", "hw.memsize")))
        return _ram_linux()
    except Exception:
        return None


def apple_gpu():
    """Apple Silicon has no separate video memory: the GPU may use about 2/3 of RAM (3/4 on big Macs)."""
    if not APPLE_SILICON:
        return None
    try:
        total = int(_out("sysctl", "-n", "hw.memsize")) / 2**30
        return {"name": _out("sysctl", "-n", "machdep.cpu.brand_string") or "Apple Silicon",
                "vram_gb": total * (2 / 3 if total <= 36 else 3 / 4)}
    except Exception:
        return None
