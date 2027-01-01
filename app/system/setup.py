"""First start: is everything Efia needs on this computer? If not, offer to install or start it.
Nothing is installed without the user pressing the button."""
import asyncio
import os
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

import httpx

from ..models import engine
from ..config import DATA, load_settings

job = {"status": "", "completed": 0, "total": 0, "error": ""}  # "" | downloading | installing | starting | error
_task = None
WIN_URL = "https://ollama.com/download/OllamaSetup.exe"
LINUX_COMMAND = "curl -fsSL https://ollama.com/install.sh | sh"  # needs the password, so the user runs it
MAC_URL = "https://ollama.com/download/Ollama-darwin.zip"


def find_ollama():
    """What to launch to get Ollama running, or None if it is not installed."""
    if sys.platform == "win32":
        p = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama app.exe"
        if p.exists():
            return [str(p)]
    elif sys.platform == "darwin":
        for p in (Path("/Applications/Ollama.app"), Path.home() / "Applications" / "Ollama.app"):
            if p.exists():
                return ["open", "-g", str(p)]
    exe = shutil.which("ollama") or next((p for p in ("/opt/homebrew/bin/ollama", "/usr/local/bin/ollama") if Path(p).exists()), None)
    return [exe, "serve"] if exe else None


def _base():
    return load_settings()["base_url"].rstrip("/").removesuffix("/v1")


async def _models():
    """Number of installed models, or None when Ollama does not answer."""
    try:
        async with httpx.AsyncClient(timeout=3) as c:
            r = await c.get(_base() + "/api/tags")
            r.raise_for_status()
            return len(r.json().get("models") or [])
    except Exception:
        return None


async def status():
    n = await _models()
    local = urlparse(_base()).hostname in ("localhost", "127.0.0.1", "::1")
    state = "running" if n is not None else "remote" if not local else "stopped" if find_ollama() else "missing"
    return {"ollama": state, "models": n or 0, "job": job if job["status"] else None,
            "can_install": sys.platform in ("win32", "darwin"),
            "command": LINUX_COMMAND if sys.platform.startswith("linux") else "", "api": bool(load_settings().get("providers"))}


def start(update=False):
    """Install Ollama if it is missing (or replace it with the newest version), then make sure it is running."""
    global _task
    if _task and not _task.done():
        return
    job.update(status="starting", completed=0, total=0, error="")
    _task = asyncio.create_task(_run(update))


async def _run(update=False):
    try:
        old = await engine.installed() if update else None
        if update or not find_ollama():
            await _install()
        if await _models() is None:
            job["status"] = "starting"
            cmd = find_ollama()
            if not cmd:
                raise RuntimeError("Ollama не нашлась после установки. Установите её вручную: ollama.com/download")
            flags = {"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP} if sys.platform == "win32" else {"start_new_session": True}
            subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **flags)
            for _ in range(60):
                await asyncio.sleep(1)
                if await _models() is not None:
                    break
            else:
                raise RuntimeError("Ollama не запустилась за минуту. Запустите её вручную.")
        if old:
            for _ in range(20):  # the new one may need a moment to take over
                if (now := await engine.installed()) and now != old:
                    break
                await asyncio.sleep(1)
            else:
                raise RuntimeError("Ollama не обновилась. Обновите её вручную: ollama.com/download")
        job["status"] = ""
    except Exception as e:
        job.update(status="error", error=(str(e) or type(e).__name__)[:300])


async def download(url, target):
    from ..chat.builtin_tools import tor_wait, web_client
    s = load_settings()
    if err := await tor_wait(s):
        raise RuntimeError(err)
    async with web_client(s, timeout=httpx.Timeout(60, connect=15)) as c:
        async with c.stream("GET", url) as r:
            r.raise_for_status()
            job["total"] = int(r.headers.get("content-length") or 0)
            with open(target, "wb") as f:
                async for chunk in r.aiter_bytes(1 << 20):
                    f.write(chunk)
                    job["completed"] += len(chunk)


def signed_by_ollama(path):
    """The installer must carry a valid signature of Ollama itself."""
    if sys.platform == "win32":
        ps = "$s=Get-AuthenticodeSignature -LiteralPath $env:ORIN_F; if($s.Status -eq 'Valid' -and $s.SignerCertificate.Subject -match 'O=\"?Ollama'){'yes'}"
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                           env={**os.environ, "ORIN_F": str(path)}, creationflags=subprocess.CREATE_NO_WINDOW)
        return r.stdout.strip() == "yes"
    return subprocess.run(["spctl", "--assess", "--type", "execute", str(path)], capture_output=True).returncode == 0 and \
        subprocess.run(["codesign", "--verify", "--deep", "--strict", str(path)], capture_output=True).returncode == 0


async def _quit_ollama_mac():
    """Closes the app and its server, and nothing else that is called ollama."""
    for sig in ("-TERM", "-KILL"):
        await asyncio.to_thread(subprocess.run, ["pkill", sig, "-f", "/Ollama.app/Contents/"], capture_output=True)
        for _ in range(20):
            if await _models() is None:
                return
            await asyncio.sleep(0.5)


def _swap(new, dest, aside):
    """Puts the new app in place of the old one. If that fails, the old one goes back."""
    if dest.exists():
        shutil.move(str(dest), str(aside))
    try:
        shutil.move(str(new), str(dest))
    except Exception:
        shutil.rmtree(dest, ignore_errors=True)
        if aside.exists():
            shutil.move(str(aside), str(dest))
        raise


async def _install():
    have = find_ollama()
    if sys.platform == "darwin" and have and have[0] != "open":
        raise RuntimeError("Ollama установлена через Homebrew. Обновите её командой: brew upgrade ollama")
    job["status"] = "downloading"
    tmp = DATA / "setup"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    try:
        if sys.platform == "win32":
            exe = tmp / "OllamaSetup.exe"
            await download(WIN_URL, exe)
            job["status"] = "installing"
            if not await asyncio.to_thread(signed_by_ollama, exe):
                raise RuntimeError("Подпись установщика Ollama не подтвердилась, он удалён.")
            p = await asyncio.create_subprocess_exec(str(exe), "/SILENT", "/NORESTART", "/SUPPRESSMSGBOXES", "/CLOSEAPPLICATIONS", "/FORCECLOSEAPPLICATIONS")
            if await p.wait():
                raise RuntimeError("Установка Ollama не завершилась.")
        elif sys.platform == "darwin":
            z = tmp / "Ollama.zip"
            await download(MAC_URL, z)
            job["status"] = "installing"
            r = await asyncio.to_thread(subprocess.run, ["ditto", "-xk", str(z), str(tmp)], capture_output=True)
            app = tmp / "Ollama.app"
            if r.returncode or not await asyncio.to_thread(signed_by_ollama, app):
                raise RuntimeError("Подпись Ollama не подтвердилась, загруженный файл удалён.")
            if have:
                dest = Path(have[-1])
                if not os.access(dest.parent, os.W_OK):
                    raise RuntimeError("Нет прав заменить Ollama. Обновите её вручную: ollama.com/download")
                await _quit_ollama_mac()
            else:
                dest = (Path("/Applications") if os.access("/Applications", os.W_OK) else Path.home() / "Applications") / "Ollama.app"
                dest.parent.mkdir(exist_ok=True)
            await asyncio.to_thread(_swap, app, dest, tmp / "Old.app")
        else:
            raise RuntimeError("Установите Ollama командой с сайта ollama.com/download")
    finally:
        await asyncio.to_thread(shutil.rmtree, tmp, True)
