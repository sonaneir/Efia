"""Linux: entry in the applications menu, one window at a time, and the system libraries the window needs."""
import os
import shutil
import socket
import subprocess
import sys
import threading
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
APP = "efia"  # name of the .desktop file: this is how the system connects the window with its icon


def missing():
    """System libraries that Qt and its browser need and this system does not have: pip does not bring them."""
    import PyQt6
    qt = Path(PyQt6.__file__).parent / "Qt6"
    found = set()
    for f in ("plugins/platforms/libqxcb.so", "lib/libQt6WebEngineCore.so.6", "lib/libQt6Gui.so.6", "lib/libQt6Multimedia.so.6"):
        if (qt / f).exists():
            out = subprocess.run(["ldd", str(qt / f)], capture_output=True, text=True, env={**os.environ, "LC_ALL": "C"}).stdout
            found |= {line.split()[0] for line in out.splitlines() if "not found" in line and line.startswith("\t")}
    return sorted(found)


def _share():
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")


def _quote(path):
    """The Exec line has its own escaping rules."""
    s = str(path)
    for ch in '\\"`$':
        s = s.replace(ch, "\\" + ch)
    return '"' + s.replace("\\", "\\\\").replace("%", "%%") + '"'


def install():
    icons, apps = _share() / "icons" / "hicolor", _share() / "applications"
    for size, src in (("512x512", "icon.png"), ("scalable", "icon.svg")):
        d = icons / size / "apps"
        d.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "static" / src, d / (APP + Path(src).suffix))
    apps.mkdir(parents=True, exist_ok=True)
    f = apps / f"{APP}.desktop"
    f.write_text(f"""[Desktop Entry]
Type=Application
Name=Efia
Comment=Chat with local AI models
Exec={_quote(ROOT / "run.sh")}
Icon={APP}
Terminal=false
Categories=Utility;Development;
StartupWMClass={APP}
StartupNotify=true
""", "utf-8")
    f.chmod(0o755)
    for cmd in (["update-desktop-database", str(apps)], ["gtk-update-icon-cache", "-q", "-t", str(icons)]):
        if shutil.which(cmd[0]):
            subprocess.run(cmd, capture_output=True)
    return f


def identity():
    """Window name for the dock, before Qt starts."""
    from PyQt6.QtGui import QGuiApplication
    QGuiApplication.setApplicationName(APP)
    QGuiApplication.setApplicationDisplayName("Efia")
    QGuiApplication.setDesktopFileName(APP)


_lock = None
on_second_start = []  # called when the user starts Efia again: shows the window


def single_instance(data):
    """True when no other Efia uses this data folder. The other one is asked to show its window."""
    global _lock
    name = f"\0efia-{os.getuid()}-{zlib.crc32(str(Path(data).resolve()).encode())}"  # lives in the kernel, leaves no file behind
    _lock = socket.socket(socket.AF_UNIX)
    try:
        _lock.bind(name)
    except OSError:
        try:
            _lock.connect(name)
        except OSError:
            pass
        return False
    _lock.listen(2)

    def wait():
        while True:
            try:
                _lock.accept()[0].close()
            except OSError:
                return
            for f in on_second_start:
                try:
                    f()
                except Exception as e:
                    print(f"show window: {e}")
    threading.Thread(target=wait, daemon=True).start()
    return True


def copy(text):
    for cmd in (["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "-ib"]):
        if shutil.which(cmd[0]) and (cmd[0] != "wl-copy" or os.environ.get("WAYLAND_DISPLAY")):
            try:
                # these stay in the background to hold the clipboard: do not wait for their output
                return subprocess.run(cmd, input=text.encode(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3).returncode == 0
            except Exception:
                pass
    return False  # the page then uses the browser's own way


def dark():
    try:
        out = subprocess.run(["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"], capture_output=True, text=True, timeout=2).stdout
        return "light" not in out and "default" not in out
    except Exception:
        return True


if __name__ == "__main__":
    print(" ".join(missing()) if sys.argv[1:] == ["check"] else install())
