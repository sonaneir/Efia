"""Orin — desktop chat for local LLMs with web access, MCP and skills.

    python main.py            # opens a desktop window
    python main.py --browser  # opens in your browser instead
    python main.py --server   # API/UI server only (http://127.0.0.1:8765)
"""
import asyncio
import os
import socket
import sys
import threading
import time
import webbrowser

import uvicorn

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if sys.stderr is None or sys.stdout is None:  # pythonw: no console; MCP stdio needs a real stderr
    _log = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "localmind.log"), "a", encoding="utf-8")
    sys.stdout = sys.stdout or _log
    sys.stderr = sys.stderr or _log
from app.server import app  # noqa: E402


def free_port(start=8765):
    for p in range(start, start + 50):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", p)) != 0:
                return p
    raise RuntimeError("нет свободного порта")


def _hwnd(title="Orin"):
    """Top-level window of THIS process with the given title (Windows only)."""
    import ctypes
    from ctypes import wintypes
    u, pid, found = ctypes.windll.user32, os.getpid(), []
    proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(h, _):
        p = wintypes.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and u.IsWindowVisible(h):
            buf = ctypes.create_unicode_buffer(256)
            u.GetWindowTextW(h, buf, 256)
            if buf.value == title:
                found.append(h)
                return False
        return True

    u.EnumWindows(proc(cb), 0)
    return found[0] if found else None


# window edges the page can start a resize from
_EDGES = {"l": 1, "r": 2, "t": 3, "tl": 4, "tr": 5, "b": 6, "bl": 7, "br": 8}


class WindowApi:
    """Called from the page (window.pywebview.api.*): traffic lights + edge resizing."""
    _win = None
    _max = False

    def close(self):
        self._win.destroy()

    def minimize(self):
        self._win.minimize()

    def maximize(self):
        self._win.restore() if self._max else self._win.maximize()
        self._max = not self._max

    def resize(self, edge, x=None, y=None):
        """Start resizing from a window edge. Windows ignores SC_SIZE for borderless windows,
        so we follow the cursor ourselves until the left button is released.
        x, y: where the press happened (physical screen px), sent by the page so a late
        start of this thread can't misread the starting point."""
        if sys.platform == "win32" and edge in _EDGES:
            threading.Thread(target=_drag_resize, args=(edge, x, y), daemon=True).start()


def _drag_resize(edge, x=None, y=None):
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    h = _hwnd()
    if not h or u.IsZoomed(h):
        return
    r0, p0, p = wintypes.RECT(), wintypes.POINT(), wintypes.POINT()
    u.GetWindowRect(h, ctypes.byref(r0))
    if x is not None and y is not None:
        p0.x, p0.y = int(x), int(y)
    else:
        u.GetCursorPos(ctypes.byref(p0))
    min_w, min_h = 820, 560
    last = None
    while u.GetAsyncKeyState(0x01) & 0x8000:  # VK_LBUTTON held
        u.GetCursorPos(ctypes.byref(p))
        dx, dy = p.x - p0.x, p.y - p0.y
        left, top, right, bottom = r0.left, r0.top, r0.right, r0.bottom
        if "l" in edge:
            left = min(r0.left + dx, r0.right - min_w)
        if "r" in edge:
            right = max(r0.right + dx, r0.left + min_w)
        if "t" in edge:
            top = min(r0.top + dy, r0.bottom - min_h)
        if "b" in edge:
            bottom = max(r0.bottom + dy, r0.top + min_h)
        rect = (left, top, right, bottom)
        if rect != last:
            # SWP_NOZORDER | SWP_NOACTIVATE
            u.SetWindowPos(h, None, left, top, right - left, bottom - top, 0x0004 | 0x0010)
            last = rect
        time.sleep(1 / 120)


def style_window(title):
    """Windows: our icon on the window/taskbar and rounded Win11 corners."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        u = ctypes.windll.user32
        ico = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "icon.ico")
        hwnd = None
        for _ in range(100):
            hwnd = _hwnd(title)
            if hwnd:
                break
            time.sleep(0.05)
        u.LoadImageW.restype = ctypes.c_void_p
        u.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
        for size, which in ((16, 0), (32, 1)):  # ICON_SMALL, ICON_BIG
            h = u.LoadImageW(None, ico, 1, size, size, 0x10)  # IMAGE_ICON, LR_LOADFROMFILE
            u.SendMessageW(hwnd, 0x80, which, h)  # WM_SETICON
        # rounded corners (Windows 11): DWMWA_WINDOW_CORNER_PREFERENCE=33, DWMWCP_ROUND=2
        pref = ctypes.c_int(2)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(hwnd), 33, ctypes.byref(pref), 4)
    except Exception as e:
        print(f"window style: {e}")


def _theme_bg():
    """Window background shown while the page repaints (e.g. during resize): match the app theme."""
    if sys.platform == "win32":
        try:
            import winreg
            k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
            light, _ = winreg.QueryValueEx(k, "AppsUseLightTheme")
            return "#f4f3f0" if light else "#141415"
        except OSError:
            pass
    return "#141415"


APP_ID = "Orin.Desktop"  # keep in sync with install_shortcuts.ps1


def main():
    port = int(os.environ.get("LOCALMIND_PORT") or free_port())
    url = f"http://127.0.0.1:{port}"
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))

    if "--server" in sys.argv:
        print(f"Orin: {url}")
        asyncio.run(server.serve())
        return

    if sys.platform == "win32":
        # Own taskbar identity instead of "Python": matches the AppUserModelID on the Orin shortcut,
        # so the taskbar button and pins use Orin's icon.
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
        except Exception as e:
            print(f"app id: {e}")

    t = threading.Thread(target=lambda: asyncio.run(server.serve()), daemon=True)
    t.start()
    while not server.started:
        time.sleep(0.05)
    print(f"Orin: {url}")

    if "--browser" not in sys.argv:
        try:
            import webview
            api = WindowApi()
            win = webview.create_window("Orin", url, width=1280, height=840, min_size=(820, 560),
                                        background_color=_theme_bg(), frameless=True, easy_drag=False, js_api=api)
            api._win = win
            win.events.shown += lambda: style_window("Orin")
            webview.start()
            server.should_exit = True
            t.join(5)
            return
        except Exception as e:
            print(f"Окно не открылось ({e}), открываю в браузере")
    webbrowser.open(url)
    try:
        t.join()
    except KeyboardInterrupt:
        server.should_exit = True


if __name__ == "__main__":
    main()
