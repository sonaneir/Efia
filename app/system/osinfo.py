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


_cpu_last = None


def _cpu_ticks():
    """(busy, total) since the computer started, in any unit."""
    import ctypes
    if sys.platform == "win32":
        idle, kernel, user = (ctypes.c_ulonglong() for _ in range(3))
        ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user))
        total = kernel.value + user.value  # kernel time includes idle time
        return total - idle.value, total
    if sys.platform == "darwin":
        lib = ctypes.CDLL("/usr/lib/libSystem.dylib")
        lib.mach_host_self.restype = ctypes.c_uint
        n, count = (ctypes.c_uint * 4)(), ctypes.c_uint(4)  # user, system, idle, nice
        if lib.host_statistics(ctypes.c_uint(lib.mach_host_self()), 3, n, ctypes.byref(count)):
            raise OSError("host_statistics")
        return sum(n) - n[2], sum(n)
    with open("/proc/stat") as f:
        n = [int(x) for x in f.readline().split()[1:9]]
    return sum(n) - n[3] - n[4], sum(n)


def cpu():
    """Processor load in percent since the previous call, or None (also on the first call)."""
    global _cpu_last
    try:
        now, last = _cpu_ticks(), _cpu_last
        _cpu_last = now
        if not last or now[1] <= last[1]:
            return None
        return round(max(0.0, min(1.0, (now[0] - last[0]) / (now[1] - last[1]))) * 100)
    except Exception:
        return None


def parse_ioreg(text):
    m = re.search(r'"Device Utilization %"\s*=\s*(\d+)', text)
    return min(100, int(m.group(1))) if m else None


def apple_gpu_load():
    """Load of the graphics part of an Apple chip in percent, or None. Needs no administrator rights."""
    try:
        return parse_ioreg(_out("ioreg", "-r", "-d", "1", "-w", "0", "-c", "IOAccelerator")) if APPLE_SILICON else None
    except Exception:
        return None


def memory_pressure():
    """macOS: 1 normal, 2 warning, 4 critical. A full-looking memory is normal there, this says whether it is a problem."""
    try:
        return int(_out("sysctl", "-n", "kern.memorystatus_vm_pressure_level")) if sys.platform == "darwin" else None
    except Exception:
        return None


def amd_linux(root="/sys/class/drm"):
    """AMD card on Linux: {'name', 'used', 'total', 'util'}, or None. Graphics built into a processor is skipped: its own memory is tiny."""
    from pathlib import Path
    best = None
    for d in Path(root).glob("card*/device"):
        try:
            total = int((d / "mem_info_vram_total").read_text())
            if total < 3 * 2**30 or (best and total <= best["total"]):
                continue
            busy = d / "gpu_busy_percent"
            best = {"name": "AMD Radeon", "total": total, "used": int((d / "mem_info_vram_used").read_text()),
                    "util": int(busy.read_text()) if busy.exists() else 0}
        except (OSError, ValueError):
            continue
    return best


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
