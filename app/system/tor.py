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
import shutil
import socket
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
# the same files on GitHub, for networks where no torproject.org site opens: Efia itself came from there.
# A new version: put the files into a new release, then change the version and the sums here.
COPY, COPY_VERSION = "https://github.com/sonaneir/Efia/releases/download/tor-16.0.4/", "16.0.4"
COPY_SHA256 = {
    "linux-aarch64": "e0d3c391e5e94a9052e2a88c3d37548923b6f4a1b6011645d399a0ee7932ce98",
    "linux-x86_64": "a5ac5838df392c793e98170ff86b4de01d85e9ac11a6471e5c8b6b60c83fc6c7",
    "macos-aarch64": "cad68d130daeaa24a10a6dd3c42174f5c20cbc0a91e84a9e0a88422fafebf0c8",
    "macos-x86_64": "ef8d2b4e251b4649816caccac4b1006c0b44aa1d61ee7f08f3e10bb7724a6fd0",
    "windows-x86_64": "a604c095282582fb7a466a47c945715f0ea148cbe8bbfe71a070970c702dbbd9",
}
PORT = 9077
STALL = {"snowflake": 120}  # seconds without bootstrap progress before trying the next way in; the rest wait 45

# error: what failed ("download" or "connect"), detail: the technical reason
state = {"state": "off", "progress": 0, "message": "", "mode": "", "error": "", "detail": ""}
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
    if state["state"] == "ready" and not ready():  # it was closed or has crashed
        _set("error", "Tor остановился.", error="connect", detail="tor stopped")
    return dict(state)


def _set(st, msg="", **kw):
    state.update(state=st, message=msg, **kw)


def _no_window():
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}


# ---------------------------------------------------------------- install
async def _latest(fetch, dist):
    html = await fetch(dist)
    vers = [v for v in re.findall(r'href="(\d+(?:\.\d+)+)/"', html)]
    vers.sort(key=lambda v: [int(x) for x in v.split(".")])
    if not vers:
        raise RuntimeError("не удалось узнать версию Tor")
    return vers[-1]


def _works():
    """An interrupted or damaged copy must not stay forever."""
    return not _trouble()


def _trouble():
    """Why the copy on the disk does not run, or ''."""
    if not (EXE.exists() and PT_CONFIG.exists()):
        return "files are missing"
    try:
        r = subprocess.run([str(EXE), "--version"], cwd=str(EXE.parent), capture_output=True, timeout=60, env=_env(), **_no_window())
    except subprocess.TimeoutExpired:
        return ""  # slow, not broken
    except OSError as e:
        return str(e)
    if r.returncode == 0:
        return ""
    said = (r.stderr or r.stdout).decode("utf-8", "replace").strip()[-200:]
    return said or (f"stopped by the system, signal {-r.returncode}" if r.returncode < 0 else f"exit code {r.returncode}")


def _sign(folder):
    """Tor's builds for Apple chips come with a broken signature, and macOS kills such a program at once.
    Their sha256 has been checked by now, so they get a local signature, as Homebrew does with what it installs."""
    for f in sorted(p for p in folder.rglob("*") if p.is_file()):
        with open(f, "rb") as x:
            if x.read(4) not in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe"):  # only programs and libraries
                continue
        r = subprocess.run(["/usr/bin/codesign", "--force", "--sign", "-", str(f)], capture_output=True, text=True)
        if r.returncode:
            print(f"tor: codesign {f.name}: {r.stderr.strip()[-200:]}", flush=True)


async def install():
    """Download + verify (sha256 from torproject.org, or from this file for the copy on GitHub) + unpack. Direct connection: it's Tor itself."""
    if await asyncio.to_thread(_works):
        return
    DIR.mkdir(parents=True, exist_ok=True)
    errors = []
    for fetch in (_fetch, _curl):  # the system's curl knows its certificates and gets through where Python does not
        for dist in (*MIRRORS, COPY):
            try:
                return await _download(dist, fetch)
            except StartError:  # the same files everywhere: another site will not help
                raise
            except Exception as e:
                errors.append(f"{dist.split('/')[2]}: {type(e).__name__} {e}".strip()[:160])
                print(f"tor: {errors[-1]}", flush=True)
    raise DownloadError("; ".join(errors))


class DownloadError(RuntimeError):
    pass


class StartError(RuntimeError):
    pass


async def _fetch(url, to=None):
    """Text of a page, or the file saved to `to`."""
    async with httpx.AsyncClient(timeout=httpx.Timeout(30, connect=10), follow_redirects=True) as c:
        if not to:
            return (await c.get(url)).raise_for_status().text
        async with c.stream("GET", url) as r:
            r.raise_for_status()
            total, got = int(r.headers.get("content-length") or 0), 0
            with open(to, "wb") as f:
                async for chunk in r.aiter_bytes(1 << 16):
                    f.write(chunk)
                    got += len(chunk)
                    if total:
                        state["progress"] = int(got * 100 / total)


async def _curl(url, to=None):
    cmd = ["curl", "-fsSL", "--connect-timeout", "10", "--speed-time", "30", "--speed-limit", "500", "--retry", "2", *(["-o", str(to)] if to else []), url]
    r = await asyncio.to_thread(subprocess.run, cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **_no_window())
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[-120:] or f"curl {r.returncode}")
    return r.stdout


async def _download(dist, fetch):
    _set("downloading", "Скачиваю Tor…", progress=0, error="", detail="")
    if dist == COPY:
        name, where, sha = f"tor-expert-bundle-{_bundle()}-{COPY_VERSION}.tar.gz", COPY, COPY_SHA256[_bundle()]
    else:
        ver = await _latest(fetch, dist)
        name, where = f"tor-expert-bundle-{_bundle()}-{ver}.tar.gz", f"{dist}{ver}/"
        m = re.search(r"([0-9a-f]{64})\s+" + re.escape(name), await fetch(f"{where}sha256sums-signed-build.txt"))
        if not m:
            raise RuntimeError("no checksum for " + name)
        sha = m.group(1)
    tmp, new = DIR / (name + ".part"), DIR / "new"
    try:
        await fetch(where + name, tmp)
        if hashlib.sha256(tmp.read_bytes()).hexdigest() != sha:
            raise RuntimeError("checksum does not match")
        await asyncio.to_thread(_unpack, tmp, new)
    finally:
        tmp.unlink(missing_ok=True)
        shutil.rmtree(new, ignore_errors=True)
    if why := await asyncio.to_thread(_trouble):
        raise StartError(why)


def _unpack(archive, new):
    """Aside first, then into place at once: closing Efia in the middle leaves no half of Tor."""
    shutil.rmtree(new, ignore_errors=True)
    with tarfile.open(archive) as t:
        t.extractall(new, filter="data")
    if sys.platform == "darwin":
        _sign(new / "tor")
    shutil.rmtree(EXE.parent, ignore_errors=True)
    os.replace(new / "tor", EXE.parent)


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
        elif "[err]" in line or "[warn]" in line:
            print(f"tor: {line.strip()}", flush=True)
            if "Fixing permissions" not in line and "Is this what you wanted" not in line:
                state["detail"] = re.sub(r"^.*?\[\w+\] ", "", line.strip())[:200]


def _free_port():
    """The usual port, or any free one when another program holds it (a second Efia, for example)."""
    for port in (PORT, 9077, 0):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return s.getsockname()[1]
            except OSError:
                continue
    return PORT


async def _try(mode):
    global _proc, PORT
    _kill()
    PORT = _free_port()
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
        if _proc.poll() is not None or time.time() - last[0] > STALL.get(mode, 45):
            return False


async def _run():
    try:
        _set("starting", "Подключаюсь к Tor…", progress=0, error="", detail="")
        await asyncio.to_thread(_kill_orphans)
        await install()
        for mode in ("direct", "obfs4", "snowflake"):
            if await _try(mode):
                _set("ready", "Tor подключён" + ("" if mode == "direct" else f" (мосты {mode})"), progress=100, mode=mode)
                return
        _kill()
        _set("error", "Не удалось подключиться к Tor ни напрямую, ни через мосты.", error="connect")
    except asyncio.CancelledError:
        _kill()
        _set("off")
        raise
    except Exception as e:
        _kill()
        print(f"tor: {type(e).__name__}: {e}", flush=True)
        download = isinstance(e, DownloadError)
        _set("error", "Не удалось скачать Tor." if download else "Tor не запустился.", error="download" if download else "connect",
             detail=(str(e) if isinstance(e, (DownloadError, StartError)) else f"{type(e).__name__}: {e}")[:400])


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
