"""Updating Efia from inside the app: the button next to the version number.

A copy made with git is moved forward with git, a downloaded folder is replaced from a zip. data/ is never touched.
Everything that needs the internet happens while Efia still works, so a lost connection changes nothing. Then Efia closes,
and this file, started as a separate program, installs new packages (Windows locks the files of running ones) and opens
Efia again. If the packages cannot be installed, the previous version is put back.
"""
import asyncio
import json
import os
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = os.environ.get("ORIN_UPDATE_REPO") or "https://github.com/sonaneir/Efia"  # the variables are for tests
RAW = os.environ.get("ORIN_UPDATE_RAW") or "https://raw.githubusercontent.com/sonaneir/Efia/main"
ZIP = os.environ.get("ORIN_UPDATE_ZIP") or "https://codeload.github.com/sonaneir/Efia/zip/refs/heads/main"
NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0

VERSION = (ROOT / "VERSION").read_text("utf-8").strip() if (ROOT / "VERSION").exists() else "0"
TEST = os.environ.get("EFIA_TEST", "")  # a pull request opened by tests/try_pr.py: says so, and never updates itself
state = {"version": VERSION + (f" · {TEST}" if TEST else ""), "latest": "", "status": "", "error": ""}  # status: "", "downloading", "restarting"
restart = None  # set by main.py: closes the window or the server


def _num(v):
    try:
        return tuple(int(x) for x in v.strip().split("."))
    except ValueError:
        return (0,)


def info():
    return {**state, "available": not TEST and _num(state["latest"]) > _num(VERSION)}


async def check(s):
    """Asks GitHub for the newest version number. Goes through the proxy or Tor when they are on."""
    from .chat.builtin_tools import tor_wait, web_client
    if await tor_wait(s):
        raise RuntimeError("Не удалось проверить обновления: нет связи")
    try:
        async with web_client(s) as c:
            r = await c.get(RAW + "/VERSION")
            r.raise_for_status()
    except Exception:
        raise RuntimeError("Не удалось проверить обновления: нет связи")
    state["latest"] = r.text.strip()[:20]
    return info()


async def check_loop(load_settings):
    await asyncio.sleep(15)
    while True:
        s = load_settings()
        if s.get("check_updates"):
            try:
                await check(s)
            except RuntimeError:
                pass
        await asyncio.sleep(24 * 3600)


def _run(cmd, env=None, timeout=600):
    r = subprocess.run([str(c) for c in cmd], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=timeout, stdin=subprocess.DEVNULL, creationflags=NO_WINDOW, env={**os.environ, **(env or {})})
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip()[-400:])
    return r.stdout.strip()


def _python():
    p = ROOT / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    return p if p.exists() else Path(sys.executable)


def _get_packages(requirements, work, env):
    """Downloads packages for the new requirements.txt. Returns their folder, or None when nothing changed."""
    old = (ROOT / "requirements.txt").read_text("utf-8").split()
    if requirements.split() == old:
        return None
    (work / "requirements.txt").write_text(requirements, "utf-8")
    _run([_python(), "-m", "pip", "wheel", "-q", "--disable-pip-version-check", "-w", work / "packages", "-r", work / "requirements.txt"], env)
    return str(work / "packages")


def _with_git(work, env):
    if _run(["git", "status", "--porcelain", "--untracked-files=no"]):
        raise RuntimeError("В папке Efia изменены файлы программы. Обновите её через git")
    _run(["git", "-c", "credential.helper=", "fetch", "-q", REPO, "main"], env)
    old, new = _run(["git", "rev-parse", "HEAD"]), _run(["git", "rev-parse", "FETCH_HEAD"])
    try:
        _run(["git", "merge-base", "--is-ancestor", old, new])
    except RuntimeError:
        raise RuntimeError("Эта копия Efia разошлась с опубликованной. Скачайте её заново")
    packages = _get_packages(_run(["git", "show", f"{new}:requirements.txt"]), work, env)
    _run(["git", "merge", "-q", "--ff-only", new])
    return {"packages": packages, "git": old}


def _with_zip(work, archive):
    with zipfile.ZipFile(archive) as z:
        z.extractall(work / "new")  # extractall drops ".." and absolute paths
    top = [p for p in (work / "new").iterdir() if p.is_dir()]
    src = top[0] if len(top) == 1 else None
    if not src or not all((src / f).is_file() for f in ("main.py", "VERSION", "requirements.txt", "app/server.py")):
        raise RuntimeError("Скачанный архив повреждён")
    return src


def _replace(src, backup):
    """Puts new files over the old ones, keeping the old ones in backup."""
    for f in [p for p in src.rglob("*") if p.is_file()]:
        rel = f.relative_to(src)
        if rel.parts[0] in ("data", ".venv", ".git"):
            continue
        dst = ROOT / rel
        if dst.exists():
            if dst.read_bytes() == f.read_bytes():
                continue
            (backup / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dst, backup / rel)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dst)


def _restore(backup):
    for f in [p for p in Path(backup).rglob("*") if p.is_file()]:
        shutil.copy2(f, ROOT / f.relative_to(backup))


async def install(s, data: Path):
    """Downloads and applies the new version, then closes Efia; finish() opens it again."""
    from .chat.builtin_tools import proxy_of, tor_wait, web_client
    if state["status"] or TEST:
        return
    state.update(status="downloading", error="")
    work = data / "update"
    try:
        if await tor_wait(s):
            raise RuntimeError("Не удалось скачать обновление: нет связи")
        proxy = proxy_of(s)
        env = {"GIT_TERMINAL_PROMPT": "0"}
        if proxy:  # git and pip must not go around the proxy
            p = proxy.replace("socks5://", "socks5h://", 1)
            env |= {"HTTPS_PROXY": p, "HTTP_PROXY": p, "ALL_PROXY": p, "https_proxy": p, "http_proxy": p, "NO_PROXY": "", "no_proxy": ""}
        shutil.rmtree(work, ignore_errors=True)
        work.mkdir(parents=True)
        if (ROOT / ".git").exists():
            if not shutil.which("git"):
                raise RuntimeError("Для обновления нужен Git")
            plan = await asyncio.to_thread(_with_git, work, env)
        else:
            archive = work / "efia.zip"
            async with web_client(s, timeout=60) as c, c.stream("GET", ZIP) as r:
                r.raise_for_status()
                with open(archive, "wb") as f:
                    async for chunk in r.aiter_bytes():
                        f.write(chunk)
            src = await asyncio.to_thread(_with_zip, work, archive)
            packages = await asyncio.to_thread(_get_packages, (src / "requirements.txt").read_text("utf-8"), work, env)
            backup = work / "backup"
            backup.mkdir()
            try:
                _replace(src, backup)
            except OSError:
                _restore(backup)
                raise
            plan = {"packages": packages, "backup": str(backup)}
        plan |= {"pid": os.getpid(), "start": _start_command()}
        (work / "plan.json").write_text(json.dumps(plan), "utf-8")
        flags = {"creationflags": 0x00000008 | 0x00000200} if sys.platform == "win32" else {"start_new_session": True}  # detached
        with open(work / "update.log", "w", encoding="utf-8") as log:
            subprocess.Popen([str(_python()), str(Path(__file__).resolve()), str(work / "plan.json")], cwd=ROOT, stdin=subprocess.DEVNULL,
                             stdout=log, stderr=log, **flags)
        state["status"] = "restarting"
        await asyncio.sleep(1)  # the page shows it
        if restart:
            restart()
    except Exception as e:
        known = isinstance(e, RuntimeError) and any("а" <= ch <= "я" for ch in str(e))
        state.update(status="", error=str(e) if known else f"Обновить не удалось: {str(e)[:200] or type(e).__name__}")


def _start_command():
    bundle = Path.home() / "Applications/Efia.app"
    if sys.platform == "darwin" and bundle.exists() and "--server" not in sys.argv:
        return ["open", "-n", str(bundle)]
    return [sys.executable, str(ROOT / "main.py"), *sys.argv[1:]]


def _wait_exit(pid, seconds=30):
    if sys.platform == "win32":
        import ctypes
        k = ctypes.windll.kernel32
        k.OpenProcess.restype = ctypes.c_void_p
        h = k.OpenProcess(0x100000, False, pid)  # SYNCHRONIZE
        if h:
            k.WaitForSingleObject(ctypes.c_void_p(h), seconds * 1000)
            k.CloseHandle(ctypes.c_void_p(h))
        return
    end = time.time() + seconds
    while time.time() < end:
        try:
            os.kill(pid, 0)
        except OSError:
            return
        time.sleep(0.2)


def finish(plan_file):
    plan = json.loads(Path(plan_file).read_text("utf-8"))
    _wait_exit(plan["pid"])
    if plan["packages"]:
        try:
            print(_run([_python(), "-m", "pip", "install", "-q", "--disable-pip-version-check", "--no-index", "--find-links", plan["packages"],
                        "-r", ROOT / "requirements.txt"]))
        except Exception as e:
            print(f"packages: {e}\nputting the previous version back")
            if plan.get("git"):
                _run(["git", "reset", "-q", "--keep", plan["git"]])
            else:
                _restore(plan["backup"])
    flags = {"creationflags": 0x00000008 | 0x00000200} if sys.platform == "win32" else {"start_new_session": True}
    subprocess.Popen(plan["start"], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **flags)


if __name__ == "__main__":
    finish(sys.argv[1])
