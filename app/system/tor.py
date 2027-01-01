"""Built-in Tor: downloads the official Tor Expert Bundle from torproject.org once, runs it
in the background and exposes a SOCKS port. If plain Tor is blocked by the provider, it falls back
to the bridges that ship with the bundle (obfs4, then snowflake)."""
import asyncio
import atexit
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import tarfile
import threading
import time

import httpx

from ..config import DATA

DIR = DATA / "tor"
EXE = DIR / "tor" / ("tor.exe" if sys.platform == "win32" else "tor")
PT_CONFIG = DIR / "tor" / "pluggable_transports" / "pt_config.json"
# official site first, then mirrors (torproject.org itself is blocked in some countries)
MIRRORS = ["https://dist.torproject.org/torbrowser/", "https://tor.eff.org/dist/torbrowser/",
           "https://archive.torproject.org/tor-package-archive/torbrowser/"]
PORT = 9077
URL = f"socks5://127.0.0.1:{PORT}"
STALL = 45  # seconds without bootstrap progress before trying the next way in

state = {"state": "off", "progress": 0, "message": "", "mode": ""}
_proc = None
_task = None
_lock = asyncio.Lock()


def _bundle():
    """Name of this computer's build in the Tor download folder."""
    arm = platform.machine().lower() in ("arm64", "aarch64")
    if sys.platform == "win32":
        return "windows-x86_64"
    return ("macos-" if sys.platform == "darwin" else "linux-") + ("aarch64" if arm else "x86_64")


def status():
    return dict(state)


def _set(st, msg="", **kw):
    state.update(state=st, message=msg, **kw)


def _no_window():
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}


# ---------------------------------------------------------------- install
async def _latest(c, dist):
    html = (await c.get(dist)).text
    vers = [v for v in re.findall(r'href="(\d+(?:\.\d+)+)/"', html)]
    vers.sort(key=lambda v: [int(x) for x in v.split(".")])
    if not vers:
        raise RuntimeError("не удалось узнать версию Tor")
    return vers[-1]


async def install():
    """Download + verify (sha256 from torproject.org) + unpack. Direct connection: it's Tor itself."""
    if EXE.exists():
        return
    DIR.mkdir(parents=True, exist_ok=True)
    errors = []
    for dist in MIRRORS:
        try:
            return await _download(dist)
        except Exception as e:
            errors.append(f"{dist.split('/')[2]}: {type(e).__name__}: {e}")
    raise RuntimeError("не удалось скачать Tor — " + "; ".join(errors))


async def _download(dist):
    async with httpx.AsyncClient(timeout=httpx.Timeout(60, connect=15), follow_redirects=True) as c:
        _set("downloading", "Скачиваю Tor с " + dist.split("/")[2] + "…", progress=0)
        ver = await _latest(c, dist)
        name = f"tor-expert-bundle-{_bundle()}-{ver}.tar.gz"
        sums = (await c.get(f"{dist}{ver}/sha256sums-signed-build.txt")).text
        m = re.search(r"([0-9a-f]{64})\s+" + re.escape(name), sums)
        if not m:
            raise RuntimeError("нет контрольной суммы для " + name)
        tmp = DIR / (name + ".part")
        h = hashlib.sha256()
        async with c.stream("GET", f"{dist}{ver}/{name}") as r:
            r.raise_for_status()
            total = int(r.headers.get("content-length") or 0)
            got = 0
            with open(tmp, "wb") as f:
                async for chunk in r.aiter_bytes(1 << 16):
                    f.write(chunk)
                    h.update(chunk)
                    got += len(chunk)
                    if total:
                        state["progress"] = int(got * 100 / total)
    if h.hexdigest() != m.group(1):
        tmp.unlink(missing_ok=True)
        raise RuntimeError("контрольная сумма Tor не совпала, файл удалён")
    with tarfile.open(tmp) as t:
        t.extractall(DIR, filter="data")
    tmp.unlink(missing_ok=True)
    if not EXE.exists():
        raise RuntimeError("в архиве нет программы tor")


# ---------------------------------------------------------------- run
def _torrc(mode):
    data = DIR / "data"
    data.mkdir(exist_ok=True)
    lines = [f"SocksPort 127.0.0.1:{PORT}", f"DataDirectory {data.as_posix()}", "ClientOnly 1",
             "AvoidDiskWrites 1", "Log notice stdout"]
    if mode != "direct":
        pt = json.loads(PT_CONFIG.read_text(encoding="utf-8"))
        for line in pt.get("pluggableTransports", {}).values():
            # already a full torrc line: "ClientTransportPlugin obfs4,... exec ${pt_path}lyrebird.exe".
            # The path is relative to tor's working folder: torrc can't quote a path with spaces.
            lines.append(line.replace("${pt_path}", "pluggable_transports/"))
        bridges = pt.get("bridges", {}).get(mode, [])
        if not bridges:
            raise RuntimeError(f"нет встроенных мостов {mode}")
        lines.append("UseBridges 1")
        lines += ["Bridge " + b for b in bridges]
    f = DIR / f"torrc-{mode}"
    f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return f


def _env():
    """On Linux Tor's own libraries lie next to it and are not found by themselves."""
    return {**os.environ, "LD_LIBRARY_PATH": str(EXE.parent)} if sys.platform.startswith("linux") else None


def _kill():
    global _proc
    if _proc and _proc.poll() is None:
        _proc.terminate()
        try:
            _proc.wait(5)
        except Exception:
            _proc.kill()
    _proc = None


atexit.register(_kill)


def _kill_orphans():
    """A tor process left behind by a crashed Efia would hold the port."""
    if sys.platform != "win32":
        subprocess.run(["pkill", "-f", "^" + re.escape(str(EXE))], capture_output=True)
        return
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='tor.exe'\" | "
          f"Where-Object {{ $_.ExecutablePath -eq '{EXE}' }} | ForEach-Object {{ Stop-Process -Id $_.ProcessId -Force }}")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, **_no_window())


def _reader(p, last):
    for line in p.stdout:
        m = re.search(r"Bootstrapped (\d+)%[^:]*: (.*)", line)
        if m:
            state["progress"] = int(m.group(1))
            last[0] = time.time()
        elif "[err]" in line or "[warn]" in line and "Problem bootstrapping" in line:
            state["detail"] = line.strip()[-200:]


async def _try(mode):
    global _proc
    _kill()
    _set("starting", {"direct": "Подключаюсь к Tor…", "obfs4": "Tor заблокирован, пробую мосты obfs4…",
                      "snowflake": "Пробую мосты snowflake…"}[mode], progress=0, mode=mode)
    _proc = subprocess.Popen([str(EXE), "-f", str(_torrc(mode))], cwd=str(EXE.parent), stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", env=_env(), **_no_window())
    last = [time.time()]
    threading.Thread(target=_reader, args=(_proc, last), daemon=True).start()
    while True:
        await asyncio.sleep(0.5)
        if state["progress"] >= 100:
            return True
        if _proc.poll() is not None or time.time() - last[0] > STALL:
            return False


async def _run():
    try:
        await install()
        await asyncio.to_thread(_kill_orphans)
        for mode in ("direct", "obfs4", "snowflake"):
            if await _try(mode):
                _set("ready", "Tor подключён" + ("" if mode == "direct" else f" (мосты {mode})"), progress=100, mode=mode)
                return
        _kill()
        _set("error", "Не удалось подключиться к Tor ни напрямую, ни через мосты.")
    except asyncio.CancelledError:
        _kill()
        _set("off")
        raise
    except Exception as e:
        _kill()
        _set("error", f"{type(e).__name__}: {e}"[:300])


def start():
    """Idempotent: starts Tor in the background unless it is already starting or running."""
    global _task
    if _task and not _task.done():
        return
    if state["state"] == "ready" and _proc and _proc.poll() is None:
        return
    _task = asyncio.get_running_loop().create_task(_run())


def stop():
    global _task
    if _task and not _task.done():
        _task.cancel()
    _task = None
    _kill()
    _set("off")


def fresh_url():
    """SOCKS URL with random credentials: Tor (IsolateSOCKSAuth) gives every client its own circuit,
    so requests can't be linked to each other and a rate-limited exit node is not reused."""
    import secrets
    return f"socks5://{secrets.token_hex(4)}:x@127.0.0.1:{PORT}"


def ready():
    return state["state"] == "ready" and _proc is not None and _proc.poll() is None
