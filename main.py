"""Efia — desktop chat for local LLMs with web access, MCP and skills.

    python main.py            # opens a desktop window
    python main.py --browser  # opens in your browser instead
    python main.py --server   # API/UI server only (http://127.0.0.1:8765)
"""
import time as _t
_T0 = _t.perf_counter()
import asyncio
import os
import socket
import sys
import threading
import time
import webbrowser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.pop("__PYVENV_LAUNCHER__", None)  # set by Efia.app on macOS; other Python programs we start must not inherit it
if sys.stderr is None or sys.stdout is None:  # pythonw: no console; MCP stdio needs a real stderr
    _log = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "localmind.log"), "a", encoding="utf-8")
    sys.stdout = sys.stdout or _log
    sys.stderr = sys.stderr or _log


def trace(label):
    """ORIN_TRACE=1: startup timings into the log."""
    if os.environ.get("ORIN_TRACE"):
        print(f"[trace] {time.perf_counter() - _T0:6.2f}s {label}", flush=True)


trace("python + stdlib")


def free_port(start=8765):
    # bind, don't connect: on Windows a connect to a closed port takes ~2 s to fail
    for p in range(start, start + 50):
        with socket.socket() as s:
            if sys.platform == "win32":
                s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            try:
                s.bind(("127.0.0.1", p))
                return p
            except OSError:
                continue
    raise RuntimeError("no free port")


def _is_python(pid):
    """Another Efia is an Efia.exe or python(w).exe process: don't mistake a browser tab titled "Efia" for it."""
    import ctypes
    from ctypes import wintypes
    k = ctypes.windll.kernel32
    k.OpenProcess.restype = ctypes.c_void_p
    hp = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not hp:
        return False
    try:
        buf, n = ctypes.create_unicode_buffer(520), wintypes.DWORD(520)
        ok = k.QueryFullProcessImageNameW(ctypes.c_void_p(hp), 0, buf, ctypes.byref(n))
        return bool(ok) and os.path.basename(buf.value).lower().startswith(("python", "efia"))
    finally:
        k.CloseHandle(ctypes.c_void_p(hp))


def _hwnd(title="Efia", visible=True, other=False):
    """Top-level window with the given title (Windows only): of THIS process, or of another one."""
    import ctypes
    from ctypes import wintypes
    u, pid, found = ctypes.windll.user32, os.getpid(), []
    proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(h, _):
        p = wintypes.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(p))
        if (p.value != pid if other else p.value == pid) and (u.IsWindowVisible(h) or not visible) \
                and (not other or _is_python(p.value)):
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


_STATE = {"max": False, "normal": None, "hwnd": None}  # our own maximize state (see WindowApi.maximize)
WIN_FILE = os.path.join(os.environ.get("LOCALMIND_DATA") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"), "window.json")


def _rect(h):
    import ctypes
    from ctypes import wintypes
    r = wintypes.RECT()
    ctypes.windll.user32.GetWindowRect(h, ctypes.byref(r))
    return [r.left, r.top, r.right, r.bottom]


def _normal_rect(h):
    """Where the window is when not minimized (Windows minimizes it while closing)."""
    import ctypes
    from ctypes import wintypes

    class WP(ctypes.Structure):
        _fields_ = [("length", wintypes.UINT), ("flags", wintypes.UINT), ("showCmd", wintypes.UINT),
                    ("ptMin", wintypes.POINT), ("ptMax", wintypes.POINT), ("rc", wintypes.RECT)]
    wp = WP(); wp.length = ctypes.sizeof(WP)
    if not ctypes.windll.user32.GetWindowPlacement(ctypes.c_void_p(h), ctypes.byref(wp)):
        return _rect(h)
    return [wp.rc.left, wp.rc.top, wp.rc.right, wp.rc.bottom]


def _work_area(h=None, rect=None):
    """Work area (screen minus taskbar) of the monitor the window / rect is on."""
    import ctypes
    from ctypes import wintypes

    class MI(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]
    u = ctypes.windll.user32
    u.MonitorFromWindow.restype = u.MonitorFromRect.restype = ctypes.c_void_p
    if h:
        mon = u.MonitorFromWindow(h, 2)  # MONITOR_DEFAULTTONEAREST
    else:
        r = wintypes.RECT(*rect)
        mon = u.MonitorFromRect(ctypes.byref(r), 2)
    mi = MI(); mi.cbSize = ctypes.sizeof(MI)
    u.GetMonitorInfoW(ctypes.c_void_p(mon), ctypes.byref(mi))
    w = mi.rcWork
    return [w.left, w.top, w.right, w.bottom]


def _place(h, r):
    import ctypes
    ctypes.windll.user32.SetWindowPos(h, None, r[0], r[1], r[2] - r[0], r[3] - r[1], 0x0004 | 0x0010)


def _frame(h, maxed):
    """Windows 11 draws rounded corners and a thin border: wanted on a normal window, gaps on a maximized one."""
    import ctypes
    ok = True
    for attr, v in ((33, 1 if maxed else 2),                       # WINDOW_CORNER_PREFERENCE: DONOTROUND / ROUND
                    (34, 0xFFFFFFFE if maxed else 0xFFFFFFFF)):    # BORDER_COLOR: NONE / DEFAULT
        ok &= ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(h), attr, ctypes.byref(ctypes.c_uint(v)), 4) == 0
    return ok  # False on Windows 10: nothing to change there


def _save_geometry(*_):
    # no window lookups here: this runs while the GUI thread waits for us, and asking the window
    # for its title would deadlock. GetWindowRect sends no messages.
    h = _STATE["hwnd"]
    if not h:
        return
    try:
        import json
        normal = _STATE["normal"] if _STATE["max"] else _normal_rect(h)
        if normal and normal[2] - normal[0] >= 400 and normal[0] > -30000:
            with open(WIN_FILE, "w", encoding="utf-8") as f:
                json.dump({"rect": normal, "max": _STATE["max"]}, f)
    except Exception as e:
        print(f"window save: {e}")


def _restore_geometry(h):
    """Put the (still hidden) window where it was last time, but fully on a screen."""
    import json
    try:
        with open(WIN_FILE, encoding="utf-8") as f:
            g = json.load(f)
    except Exception:
        g = None
    if g and len(g.get("rect", [])) == 4 and g["rect"][2] - g["rect"][0] >= 400 and g["rect"][0] > -30000:
        r = g["rect"]
    else:
        r = _rect(h)
    wa = _work_area(rect=r)
    w = min(r[2] - r[0], wa[2] - wa[0]); hh = min(r[3] - r[1], wa[3] - wa[1])
    left = min(max(r[0], wa[0]), wa[2] - w); top = min(max(r[1], wa[1]), wa[3] - hh)
    if not g:  # first start: centered on the screen
        left = wa[0] + (wa[2] - wa[0] - w) // 2; top = wa[1] + (wa[3] - wa[1] - hh) // 2
    _place(h, [left, top, left + w, top + hh])
    return bool(g and g.get("max"))


def _set_clipboard(text):
    if sys.platform == "darwin":
        import subprocess
        return subprocess.run(["pbcopy"], input=text.encode("utf-8"),
                              env={**os.environ, "LC_CTYPE": "UTF-8"}).returncode == 0
    if sys.platform != "win32":
        from app.system import linuxdesk
        return linuxdesk.copy(text)
    import ctypes
    from ctypes import wintypes
    u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
    k32.GlobalAlloc.restype = wintypes.HGLOBAL
    k32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    k32.GlobalLock.restype = ctypes.c_void_p
    k32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    k32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    u32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    data = text.encode("utf-16-le") + b"\0\0"
    for _ in range(10):  # another app may hold the clipboard for a moment
        if u32.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        return False
    try:
        u32.EmptyClipboard()
        h = k32.GlobalAlloc(0x0002, len(data))  # GMEM_MOVEABLE
        ctypes.memmove(k32.GlobalLock(h), data, len(data))
        k32.GlobalUnlock(h)
        return bool(u32.SetClipboardData(13, h))  # CF_UNICODETEXT
    finally:
        u32.CloseClipboard()


class WindowApi:
    """Called from the page (window.pywebview.api.*): window buttons + edge resizing."""
    _win = None

    def close(self):
        _save_geometry()
        self._win.destroy()

    def minimize(self):
        self._win.minimize()

    def maximize(self):
        """A frameless window maximized by Windows covers the taskbar, so fill the work area ourselves."""
        if sys.platform == "darwin":
            from app.system import macwindow
            return macwindow.zoom(self._win)
        if sys.platform != "win32":
            return
        h = _STATE["hwnd"] or _hwnd()
        if not h:
            return
        if _STATE["max"]:
            _place(h, _STATE["normal"] or _rect(h))
            _STATE["max"] = False
        else:
            _STATE["normal"] = _rect(h)
            _place(h, _work_area(h))
            _STATE["max"] = True
        _frame(h, _STATE["max"])
        self._win.evaluate_js(f"document.body.classList.toggle('maxed', {str(_STATE['max']).lower()})")

    def drag(self):
        if sys.platform == "darwin":
            from app.system import macwindow
            macwindow.drag(self._win)

    def copy(self, text):
        """Clipboard from the page: WebView2 blocks navigator.clipboard for this app."""
        return _set_clipboard(str(text))

    def is_maximized(self):
        return _STATE["max"]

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
    h = _STATE["hwnd"] or _hwnd()
    if not h or u.IsZoomed(h) or _STATE["max"]:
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


def _wake_page():
    """After a minimized window comes back, WebView2 often shows nothing but the background until the size changes.
    So change it by one pixel and back; twice, because on a busy computer the first time may come too early."""
    import ctypes
    u, h = ctypes.windll.user32, _STATE["hwnd"]
    for delay in (0.03, 0.3):
        time.sleep(delay)
        if not h or u.IsIconic(h):
            return
        left, top, right, bottom = _rect(h)
        for extra in (1, 0):  # SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE
            u.SetWindowPos(h, None, 0, 0, right - left, bottom - top + extra, 0x0002 | 0x0004 | 0x0010)
            time.sleep(0.03)


def style_window(title):
    """Windows: our icon on the window/taskbar and rounded Win11 corners."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        u = ctypes.windll.user32
        ico = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "petals.ico")
        hwnd = None
        for _ in range(100):
            hwnd = _hwnd(title, visible=False)
            if hwnd:
                break
            time.sleep(0.05)
        u.LoadImageW.restype = ctypes.c_void_p
        u.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
        for size, which in ((16, 0), (32, 1)):  # ICON_SMALL, ICON_BIG
            h = u.LoadImageW(None, ico, 1, size, size, 0x10)  # IMAGE_ICON, LR_LOADFROMFILE
            u.SendMessageW(hwnd, 0x80, which, h)  # WM_SETICON
        _frame(hwnd, _STATE["max"])
    except Exception as e:
        print(f"window style: {e}")


def _theme_bg():
    """Window background shown while the page repaints (e.g. during resize): match the app theme."""
    try:
        from app.config import load_settings
        theme = load_settings()["theme"]
        if theme in ("light", "dark"):
            return "#f4f3f0" if theme == "light" else "#141415"
    except Exception:
        pass
    if sys.platform == "win32":
        try:
            import winreg
            k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
            light, _ = winreg.QueryValueEx(k, "AppsUseLightTheme")
            return "#f4f3f0" if light else "#141415"
        except OSError:
            pass
    elif sys.platform == "darwin":
        import subprocess
        r = subprocess.run(["defaults", "read", "-g", "AppleInterfaceStyle"], capture_output=True, text=True)
        return "#141415" if "Dark" in r.stdout else "#f4f3f0"
    else:
        from app.system import linuxdesk
        return "#141415" if linuxdesk.dark() else "#f4f3f0"
    return "#141415"


def _mac_identity():
    """Dock icon and menu name: otherwise macOS shows Python's."""
    try:
        import AppKit
        info = AppKit.NSBundle.mainBundle().infoDictionary()
        info["CFBundleName"] = info["CFBundleDisplayName"] = "Efia"
        bundle = AppKit.NSBundle.mainBundle().bundlePath()
        if bundle.endswith("Efia.app"):  # the Dock takes the icon from the app itself and can tint it like all others
            from app.system import macicon
            threading.Thread(target=macicon.refresh, args=(bundle,), daemon=True).start()
            return
        icon = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "icon-mac.png")
        AppKit.NSApplication.sharedApplication().setApplicationIconImage_(
            AppKit.NSImage.alloc().initWithContentsOfFile_(icon))
    except Exception as e:
        print(f"mac identity: {e}")


APP_ID = "Efia.Desktop"  # keep in sync with install/windows.ps1


def _single_instance():
    """True if we are the only Efia window. Otherwise bring the running one to the front."""
    if "--server" in sys.argv or "--browser" in sys.argv:
        return True
    if sys.platform.startswith("linux"):
        from app.system import linuxdesk
        from app.config import DATA
        return linuxdesk.single_instance(DATA)
    if sys.platform != "win32":  # macOS itself keeps one copy of an app
        return True
    import ctypes
    k = ctypes.windll.kernel32
    k.CreateMutexW.restype = ctypes.c_void_p
    # one Efia per data folder (a test copy with its own LOCALMIND_DATA may run alongside)
    tag = "" if not os.environ.get("LOCALMIND_DATA") else "." + str(__import__("zlib").crc32(os.path.abspath(os.environ["LOCALMIND_DATA"]).lower().encode()))
    # the mutex keeps the old app name: an old copy still open must not share data/ with a new one
    _single_instance.mutex = k.CreateMutexW(None, False, "Local\\Orin.Desktop.single" + tag)
    if k.GetLastError() != 183:  # ERROR_ALREADY_EXISTS
        return True
    for _ in range(40):  # the other one may still be starting
        h = _hwnd(other=True)
        if h:
            u = ctypes.windll.user32
            if u.IsIconic(h):
                u.ShowWindow(h, 9)  # SW_RESTORE
            u.SetForegroundWindow(h)
            break
        time.sleep(0.25)
    return False


def main():
    if not _single_instance():
        return
    if sys.platform == "win32":
        from app.system import winexe, winloop
        winloop.install()
        try:  # copies installed before 1.2.1 do not have it yet
            winexe.start_alone()
        except OSError as e:
            print(f"start without arguments: {e}")
    port = int(os.environ.get("LOCALMIND_PORT") or free_port())
    url = f"http://127.0.0.1:{port}"
    box = {}

    def make_server():
        import uvicorn
        from app.server import app
        trace("app imported")
        from app import update

        def restart():  # closes the window, or just the server when there is none
            if box.get("close"):
                box["close"]()
            else:
                box["server"].should_exit = True
        update.restart = restart
        box["server"] = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
        return box["server"]

    if "--server" in sys.argv:
        server = make_server()
        print(f"Efia: {url}")
        asyncio.run(server.serve())
        return

    if sys.platform == "win32":
        # Own taskbar identity instead of "Python": matches the AppUserModelID on the Efia shortcut,
        # so the taskbar button and pins use Efia's icon.
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
        except Exception as e:
            print(f"app id: {e}")

    # the server imports and starts in the background while the window (WebView2) spins up
    t = threading.Thread(target=lambda: asyncio.run(make_server().serve()), daemon=True)
    t.start()

    def wait_server(timeout=60):
        end = time.time() + timeout
        while not (box.get("server") and box["server"].started):
            if not t.is_alive() or time.time() > end:
                return False
            time.sleep(0.01)
        trace("server started")
        print(f"Efia: {url}", flush=True)
        return True

    if "--browser" not in sys.argv:
        try:
            import webview
            api = WindowApi()
            bg = _theme_bg()
            mac = sys.platform == "darwin"  # native frame there and on Linux: our frameless window code is Windows-only
            if mac:
                _mac_identity()
            linux = sys.platform.startswith("linux")
            if linux:
                from app.system import linuxdesk
                linuxdesk.identity()
            win = webview.create_window("Efia", html=f"<body style='background:{bg}'></body>", width=1280, height=840,
                                        min_size=(820, 560), hidden=True,
                                        background_color=bg, frameless=sys.platform == "win32", easy_drag=False, js_api=api,
                                        text_select=True)
            api._win = win
            box["close"] = win.destroy
            if mac:
                from app.system import macwindow
                win.events.before_show += lambda: macwindow.unite(win)
            trace("webview imported, window created")

            def on_loaded():
                # the window stays hidden until the page is drawn: no empty frame, no jump into place
                if getattr(on_loaded, "done", False) or not (win.get_current_url() or "").startswith(url):
                    return  # the blank placeholder page, not Efia yet
                on_loaded.done = True
                trace("page loaded")
                maxed = False
                if sys.platform == "win32":
                    h = None
                    for _ in range(100):
                        h = _hwnd(visible=False)
                        if h:
                            break
                        time.sleep(0.03)
                    if h:
                        _STATE["hwnd"] = h
                        maxed = _restore_geometry(h)
                    style_window("Efia")
                time.sleep(0.15)  # let WebView2 paint the first frame
                win.show()
                trace("window shown")
                if maxed:
                    api.maximize()

            if linux:
                linuxdesk.on_second_start.append(lambda: (win.restore(), win.show()))
            win.events.loaded += on_loaded
            win.events.closing += _save_geometry
            if sys.platform == "win32":
                win.events.restored += lambda: threading.Thread(target=_wake_page, daemon=True).start()
            if mac:
                def stop_server():
                    # Cmd+Q ends the process right after this event, without returning from webview.start():
                    # stop Tor and unload the models here
                    if box.get("server"):
                        box["server"].should_exit = True
                    t.join(6)
                win.events.closing += stop_server
            def go():
                if wait_server():
                    win.load_url(url)
                else:
                    win.load_html("<body style='font:14px system-ui;padding:30px'>Efia could not start. Details: data/localmind.log</body>")
                    win.show()

            if linux:
                webview.start(go, gui="qt", icon=os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "icon.png"))
            else:
                webview.start(go)
            if box.get("server"):
                box["server"].should_exit = True
            t.join(5)
            return
        except Exception as e:
            print(f"Окно не открылось ({e}), открываю в браузере")
    wait_server()
    webbrowser.open(url)
    try:
        t.join()
    except KeyboardInterrupt:
        box["server"].should_exit = True


if __name__ == "__main__":
    main()
