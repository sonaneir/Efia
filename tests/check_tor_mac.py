"""On a Mac: the real Tor is downloaded, runs, and every program in it has a signature macOS accepts.

GitHub's Macs run with System Integrity Protection off, so a broken signature does not stop a program there
as it does on people's computers: that is why the signatures themselves are checked.
"""
import asyncio
import os
import subprocess
import sys
import tempfile
from pathlib import Path

os.environ["LOCALMIND_DATA"] = tempfile.mkdtemp(prefix="efia-tor-")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.system import tor  # noqa: E402


def broken():
    """Programs and libraries of Tor that macOS would refuse."""
    out = []
    for f in (p for p in tor.EXE.parent.rglob("*") if p.is_file()):
        if f.read_bytes()[:4] == b"\xcf\xfa\xed\xfe" and subprocess.run(["/usr/bin/codesign", "--verify", str(f)], capture_output=True).returncode:
            out.append(f.name)
    return out


tor.MIRRORS = []  # the copy on GitHub: the version whose sums are in the code
sign, tor._sign = tor._sign, lambda folder: None
asyncio.run(tor.install())
print("as published, refused:", broken() or "none")
tor._sign = sign
tor.EXE.unlink()
asyncio.run(tor.install())
bad = broken() or ([tor._trouble()] if tor._trouble() else [])
print("FAIL  Tor on a Mac has good signatures   " + str(bad) if bad else "ok    Tor on a Mac has good signatures")
sys.exit(bool(bad))
