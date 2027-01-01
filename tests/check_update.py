"""Checks of the update button: throwaway copies of Efia update themselves from a fake GitHub. Takes about a minute.

    .venv/Scripts/python tests/check_update.py      (Windows)
    .venv/bin/python tests/check_update.py          (Mac)
"""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx

from check import port

ROOT = Path(__file__).resolve().parent.parent
OLD = Path(os.environ.get("EFIA_OLD") or ROOT)  # an unpacked earlier release: checks that it updates to this one
failed = []


def check(name, ok, info=""):
    print(("ok    " if ok else "FAIL  ") + name + ("" if ok else f"   {info}"), flush=True)
    if not ok:
        failed.append(name)


def git(d, *a):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.autocrlf=false", *a], cwd=d, check=True,
                          capture_output=True, text=True).stdout.strip()


def copy(to, version, src=ROOT):
    if (src / ".git").exists():
        names = git(src, "ls-files", "-co", "--exclude-standard").splitlines()
    else:
        names = [p.relative_to(src).as_posix() for p in src.rglob("*") if p.is_file()]
    for n in names:
        if not n.startswith("docs/") and (src / n).exists():
            (to / n).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src / n, to / n)
    (to / "VERSION").write_text(version)


def pid_on(p):
    if sys.platform == "win32":
        out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True, errors="replace").stdout
        m = re.search(rf"127\.0\.0\.1:{p}\s+\S+\s+LISTENING\s+(\d+)", out)
    else:
        m = re.search(r"(\d+)", subprocess.run(["lsof", "-ti", f"tcp:{p}", "-sTCP:LISTEN"], capture_output=True, text=True).stdout)
    return int(m[1]) if m else None


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def scenario(tmp, kind, web):
    d, p = tmp / kind, port()
    d.mkdir()
    copy(d, "1.0.9", OLD)
    (d / "app/old_note.txt").write_text("old")
    if kind == "git":
        git(d, "init", "-q", "-b", "main")
        git(d, "add", "-A")
        git(d, "commit", "-qm", "old")
        git(tmp, "clone", "-q", str(d), "remote")
        git(tmp / "remote", "rm", "-rq", ".")  # files that were moved or removed since the old version
        copy(tmp / "remote", "9.9.9")
        (tmp / "remote/app/new_file.txt").write_text("new")
        git(tmp / "remote", "add", "-A")
        git(tmp / "remote", "commit", "-qm", "new")
    (d / "data").mkdir(exist_ok=True)
    (d / "data/mine.txt").write_text("keep")
    env = {**os.environ, "LOCALMIND_PORT": str(p), "ORIN_NO_MAINTENANCE": "1", "PYTHONUTF8": "1", "ORIN_UPDATE_RAW": web,
           "ORIN_UPDATE_ZIP": web + "/new.zip", "ORIN_UPDATE_REPO": str(tmp / "remote")}
    env.pop("LOCALMIND_DATA", None)
    subprocess.Popen([sys.executable, str(d / "main.py"), "--server"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def client():
        for _ in range(150):
            try:
                c = httpx.Client(base_url=f"http://127.0.0.1:{p}", timeout=30)
                c.get("/")
                return c
            except httpx.HTTPError:
                time.sleep(0.3)
        raise RuntimeError("no server")

    try:
        c = client()
        first = pid_on(p)
        check(f"{kind}: no news before asking", not c.get("/api/update").json()["available"])
        u = c.post("/api/update/check").json()
        check(f"{kind}: finds the new version", u["available"] and u["latest"] == "9.9.9", u)
        if kind == "git":
            (d / "main.py").write_text((d / "main.py").read_text("utf-8") + "\n# mine\n", "utf-8")
            c.post("/api/update/install")
            for _ in range(50):
                u = c.get("/api/update").json()
                if not u["status"]:
                    break
                time.sleep(0.2)
            check("git: changed program files are not overwritten", "через git" in u["error"] and (d / "main.py").read_text("utf-8").endswith("# mine\n"), u)
            git(d, "checkout", "-q", "main.py")
        c.post("/api/update/install")
        end = time.time() + 60
        while time.time() < end and pid_on(p) in (first, None):
            time.sleep(0.5)
        u = client().get("/api/update").json()
        check(f"{kind}: runs again as the new version", u["version"] == "9.9.9" and pid_on(p) != first, u)
        check(f"{kind}: new files are there, data stays", (d / "app/new_file.txt").exists() and (d / "data/mine.txt").read_text() == "keep")
    except Exception as e:
        log = d / "data/update/update.log"
        check(f"{kind}: finished", False, f"{e!r} {log.read_text('utf-8') if log.exists() else ''}")
    finally:
        if pid := pid_on(p):
            os.kill(pid, signal.SIGTERM)


def rollback(tmp):
    """Packages that cannot be installed: the previous version comes back."""
    d = tmp / "back"
    d.mkdir()
    copy(d, "9.9.9")
    (d / "requirements.txt").write_text("no-such-package-efia==1\n")
    w = d / "data/update"
    (w / "backup").mkdir(parents=True)
    (w / "packages").mkdir()
    (w / "backup/VERSION").write_text("1.0.9")
    (w / "plan.json").write_text(json.dumps({"pid": 0, "packages": str(w / "packages"), "backup": str(w / "backup"),
                                             "start": [sys.executable, "-c", "open('started','w')"]}))
    subprocess.run([sys.executable, str(d / "app/update.py"), str(w / "plan.json")], timeout=60, capture_output=True)
    time.sleep(1)
    check("packages failed: old version is back and started", (d / "VERSION").read_text() == "1.0.9" and (d / "started").exists())


def main():
    tmp = Path(tempfile.mkdtemp(prefix="efia-update-"))
    web = tmp / "web"
    web.mkdir()
    copy(tmp / "src", "9.9.9")
    (tmp / "src/app/new_file.txt").write_text("new")
    with zipfile.ZipFile(web / "new.zip", "w") as z:
        for f in (tmp / "src").rglob("*"):
            z.write(f, "Efia-main" / f.relative_to(tmp / "src"))
        z.writestr("Efia-main/data/mine.txt", "overwritten")
    (web / "VERSION").write_text("9.9.9\n")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), lambda *a: Quiet(*a, directory=str(web)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}"
    ts = [threading.Thread(target=scenario, args=(tmp, k, url)) for k in ("zip", "git")] + [threading.Thread(target=rollback, args=(tmp,))]
    [t.start() for t in ts]
    [t.join() for t in ts]
    time.sleep(1)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{len(failed)} failed: {failed}" if failed else "\nAll good")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
