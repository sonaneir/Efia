"""Opens the real window with an empty data folder and closes it again. Needs a screen (on a server: xvfb-run)."""
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
cmd = [sys.executable, str(ROOT / "main.py")]
if sys.platform == "darwin":
    app = Path.home() / "Applications/Efia.app/Contents/MacOS/Efia"
    if app.exists():  # the copy of Python inside Efia.app, as the launcher does it
        cmd[0] = str(app)
        os.environ["__PYVENV_LAUNCHER__"] = sys.executable

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    env = {**os.environ, "LOCALMIND_DATA": tmp, "ORIN_TRACE": "1", "ORIN_NO_MAINTENANCE": "1", "PYTHONUNBUFFERED": "1", "PYTHONUTF8": "1"}
    log = Path(tmp) / "window.log"
    with open(log, "w") as f:
        p = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT)
    end, text = time.time() + 60, ""
    while time.time() < end and p.poll() is None and "window shown" not in text:
        time.sleep(0.5)
        text = log.read_text("utf-8", "replace")
    time.sleep(3)  # a browser part that crashes does it now
    ok = "window shown" in text and p.poll() is None
    if ok and sys.platform.startswith("linux"):  # a second start must leave, not open another window
        try:
            ok = subprocess.run(cmd, cwd=ROOT, env=env, timeout=30, capture_output=True).returncode == 0 and p.poll() is None
        except subprocess.TimeoutExpired:
            ok = False
        print("second start leaves at once:", ok)
    p.terminate()
    try:
        p.wait(10)
    except subprocess.TimeoutExpired:
        p.kill()
    print(log.read_text("utf-8", "replace")[-3000:])
exe = ROOT / ".venv/Efia/Efia.exe"
if ok and exe.exists():  # docks start the program by its path alone, without main.py
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        subprocess.run([str(exe)], env={**env, "LOCALMIND_DATA": tmp, "LOCALMIND_PORT": str(port)}, timeout=30, stdin=subprocess.DEVNULL)
        end, ok = time.time() + 40, False
        while time.time() < end and not ok:
            try:
                ok = urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=3).status == 200
            except OSError:
                time.sleep(0.5)
        for line in subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True, errors="replace").stdout.splitlines():
            f = line.split()
            if len(f) == 5 and f[1] == f"127.0.0.1:{port}" and f[2].endswith(":0"):  # the one that listens: ours
                subprocess.run(["taskkill", "/F", "/T", "/PID", f[4]], capture_output=True)
        print("Efia.exe without arguments opens Efia:", ok)
print("Window: ok" if ok else f"Window: FAILED (exit code {p.returncode})")
sys.exit(not ok)
