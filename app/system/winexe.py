"""Windows: makes .venv\\Efia\\Efia.exe, a copy of pythonw.exe with Efia's name and icon.

Task Manager, docks and the volume mixer take a program's name from its exe file, so under pythonw.exe Efia was "Python".
Run by install/windows.ps1:  python app\\system\\winexe.py   (prints the path of the exe)"""
import ctypes
import shutil
import struct
import subprocess
import sys
from ctypes import wintypes as w
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
RT_ICON, RT_GROUP_ICON, RT_VERSION = 3, 14, 16


def _block(key, value=b"", children=b"", text=False):
    """One node of VS_VERSIONINFO: lengths, key, value and children, each aligned to 4 bytes."""
    pad = lambda b: b + b"\0" * (-len(b) % 4)
    head = pad(struct.pack("<HHH", 0, 0, 0) + (key + "\0").encode("utf-16le"))
    body = pad(head + value) + children if children else head + value
    return struct.pack("<HHH", len(body), len(value) // 2 if text else len(value), int(text)) + body[6:]


def _version():
    version = (ROOT / "VERSION").read_text("utf-8").strip()
    fixed = struct.pack("<13I", 0xFEEF04BD, 0x10000, 0x10000, 0, 0x10000, 0, 0x3F, 0, 0x40004, 1, 0, 0, 0)
    strings = b""
    for k, v in {"CompanyName": "Efia", "FileDescription": "Efia", "FileVersion": version, "InternalName": "Efia",
                 "OriginalFilename": "Efia.exe", "ProductName": "Efia", "ProductVersion": version}.items():
        b = _block(k, (v + "\0").encode("utf-16le"), text=True)
        strings += b + b"\0" * (-len(b) % 4)
    info = _block("StringFileInfo", children=_block("040904b0", children=strings, text=True), text=True)
    info += b"\0" * (-len(info) % 4)
    var = _block("VarFileInfo", children=_block("Translation", struct.pack("<HH", 0x409, 1200)), text=True)
    return _block("VS_VERSION_INFO", fixed, info + var)


def _resources(exe):
    """Languages of every resource of the types we replace: [(type, id, lang)]."""
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.LoadLibraryExW.restype = w.HMODULE
    k.LoadLibraryExW.argtypes = [w.LPCWSTR, w.HANDLE, w.DWORD]
    names_cb = ctypes.WINFUNCTYPE(w.BOOL, w.HMODULE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)
    langs_cb = ctypes.WINFUNCTYPE(w.BOOL, w.HMODULE, ctypes.c_void_p, ctypes.c_void_p, w.WORD, ctypes.c_void_p)
    k.EnumResourceNamesW.argtypes = [w.HMODULE, ctypes.c_void_p, names_cb, ctypes.c_void_p]
    k.EnumResourceLanguagesW.argtypes = [w.HMODULE, ctypes.c_void_p, ctypes.c_void_p, langs_cb, ctypes.c_void_p]
    k.FreeLibrary.argtypes = [w.HMODULE]
    h, out = k.LoadLibraryExW(str(exe), None, 2), []  # as data, without running it
    lang = langs_cb(lambda _h, t, n, l, _p: out.append((t, n, l)) or True)
    name = names_cb(lambda _h, t, n, _p: (k.EnumResourceLanguagesW(h, t, n, lang, None) if (n or 0) < 0x10000 else 0) or True)
    for t in (RT_ICON, RT_GROUP_ICON, RT_VERSION):
        k.EnumResourceNamesW(h, t, name, None)
    k.FreeLibrary(h)
    return out


def _rebrand(exe, ico):
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.BeginUpdateResourceW.restype = w.HANDLE
    k.UpdateResourceW.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_void_p, w.WORD, ctypes.c_char_p, w.DWORD]
    k.EndUpdateResourceW.argtypes = [w.HANDLE, w.BOOL]
    old = _resources(exe)
    h = k.BeginUpdateResourceW(str(exe), False)
    if not h:
        raise ctypes.WinError(ctypes.get_last_error())

    def put(t, n, lang, data):
        if not k.UpdateResourceW(h, t, n, lang, data, len(data) if data else 0):
            raise ctypes.WinError(ctypes.get_last_error())
    for t, n, lang in old:
        put(t, n, lang, None)
    data = ico.read_bytes()
    count = struct.unpack_from("<H", data, 4)[0]
    group = data[:6]
    for i in range(count):
        entry = data[6 + 16 * i:22 + 16 * i]
        size, offset = struct.unpack_from("<II", entry, 8)
        put(RT_ICON, i + 1, 0x409, data[offset:offset + size])
        group += entry[:12] + struct.pack("<H", i + 1)
    put(RT_GROUP_ICON, 1, 0x409, group)
    put(RT_VERSION, 1, 0x409, _version())
    if not k.EndUpdateResourceW(h, False):
        raise ctypes.WinError(ctypes.get_last_error())


def start_alone():
    """Docks remember only the path of a running program, and Efia.exe by itself is just Python, which quits at once.
    Python runs this line at every start: Efia.exe without arguments opens main.py."""
    import sysconfig
    f = Path(sysconfig.get_path("purelib")) / "efia_start.pth"
    line = ("import sys, os; len(sys.orig_argv) == 1 and os.path.basename(sys.executable).lower() == 'efia.exe' and "
            "[__import__('subprocess').Popen([sys.executable, os.path.join(r, 'main.py')], cwd=r) and os._exit(0) "
            "for r in [os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(sys.executable))))]]\n")
    if not f.exists() or f.read_text("utf-8") != line:
        f.write_text(line, "utf-8")


def build():
    base = Path(sys.base_prefix)
    out = ROOT / ".venv" / "Efia"  # next to pyvenv.cfg: that is how Python finds the packages of this environment
    exe = out / "Efia.exe"
    out.mkdir(exist_ok=True)
    try:
        for dll in [*base.glob("python3*.dll"), *base.glob("vcruntime*.dll")]:
            shutil.copy2(dll, out / dll.name)
        shutil.copy2(base / "pythonw.exe", exe)
    except PermissionError:
        raise RuntimeError("Efia is running: close it and run this again")
    _rebrand(exe, ROOT / "static" / "petals.ico")
    # antivirus or company rules may forbid an unsigned exe: then the shortcut keeps using pythonw.exe
    code = "import sys, webview, fastapi; sys.exit(0 if sys.prefix != sys.base_prefix else 3)"
    if subprocess.run([str(exe), "-c", code], timeout=60).returncode:
        raise RuntimeError("the copy does not start")
    start_alone()
    return exe


if __name__ == "__main__":
    try:
        print(build())
    except Exception as e:
        print(f"Efia.exe was not made ({e}), using pythonw.exe", file=sys.stderr)
        sys.exit(1)
