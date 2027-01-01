"""macOS: the icon inside Efia.app. Made by install/mac.sh, and renewed after an update when the picture has changed."""
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

PICTURE = Path(__file__).resolve().parent.parent.parent / "static" / "icon-mac.png"
LSREGISTER = "/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister"


def refresh(app):
    """Returns True when the icon was replaced."""
    res = Path(app) / "Contents" / "Resources"
    mark, digest = res / "efia.icns.sha", hashlib.sha256(PICTURE.read_bytes()).hexdigest()
    if (res / "efia.icns").exists() and mark.exists() and mark.read_text() == digest:
        return False
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "efia.iconset"
        folder.mkdir()
        for size in (16, 32, 128, 256, 512):
            for scale in (1, 2):
                name = f"icon_{size}x{size}{'@2x' if scale == 2 else ''}.png"
                subprocess.run(["sips", "-z", str(size * scale), str(size * scale), str(PICTURE), "--out", str(folder / name)],
                               check=True, capture_output=True)
        subprocess.run(["iconutil", "-c", "icns", str(folder), "-o", str(res / "efia.icns")], check=True, capture_output=True)
    mark.write_text(digest)
    Path(app).touch()
    subprocess.run([LSREGISTER, "-f", str(app)], capture_output=True)  # otherwise the old icon stays until the next login
    return True


if __name__ == "__main__":
    refresh(sys.argv[1])
