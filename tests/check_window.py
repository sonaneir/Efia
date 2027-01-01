"""Opens the real window with an empty data folder and closes it again. Needs a screen (on a server: xvfb-run)."""
import os
import subprocess
import sys
import tempfile
import time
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
print("Window: ok" if ok else f"Window: FAILED (exit code {p.returncode})")
sys.exit(not ok)
