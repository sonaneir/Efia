"""macOS: the page fills the title bar, its buttons work under it. Opens the real window; a folder in the first argument gets pictures of it."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

if sys.platform != "darwin":
    sys.exit(print("Only for macOS"))
tmp = tempfile.mkdtemp()
Path(tmp, "settings.json").write_text(json.dumps({"language": "en", "theme": "dark"}))
os.environ.update(LOCALMIND_DATA=tmp, ORIN_NO_MAINTENANCE="1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import AppKit  # noqa: E402
import webview  # noqa: E402
from PyObjCTools import AppHelper  # noqa: E402

import main  # noqa: E402

bad = []


def check(name, ok, info=""):
    print("ok  " if ok else "FAIL", name, "" if ok else info, flush=True)
    bad.extend([] if ok else [name])


def on_main(f):
    box, done = [], threading.Event()
    AppHelper.callAfter(lambda: (box.append(f()), done.set()))
    done.wait(10)
    return box[0] if box else None


def until(f, seconds=8):
    end = time.time() + seconds
    while time.time() < end:
        if v := f():
            return v
        time.sleep(0.2)
    return None


def look(win):
    js = win.evaluate_js
    opened = until(lambda: js("!!document.querySelector('.model-btn') && document.body.classList.contains('mac')"), 40)
    w = win.native

    def picture(name):
        if len(sys.argv) > 1:
            subprocess.run(["screencapture", "-x", "-o", "-l", str(on_main(w.windowNumber)), f"{sys.argv[1]}/{name}.png"])

    def click(selector):
        x, y = json.loads(js(f"(r => JSON.stringify([r.x + r.width / 2, r.y + r.height / 2]))(document.querySelector('{selector}').getBoundingClientRect())"))

        def go():
            at = AppKit.NSMakePoint(x, w.frame().size.height - y)
            for kind in (AppKit.NSEventTypeLeftMouseDown, AppKit.NSEventTypeLeftMouseUp):
                w.sendEvent_(AppKit.NSEvent.mouseEventWithType_location_modifierFlags_timestamp_windowNumber_context_eventNumber_clickCount_pressure_(
                    kind, at, 0, time.time(), w.windowNumber(), None, 0, 1, 1.0))
        on_main(go)

    def buttons():
        r = [(lambda b: b.convertRect_toView_(b.bounds(), None))(w.standardWindowButton_(k)) for k in (0, 1, 2)]
        return r[0].origin.x, r[2].origin.x + r[2].size.width, w.frame().size.height - (r[0].origin.y + r[0].size.height / 2)
    check("the page opens", opened)
    until(lambda: on_main(w.isVisible), 20)
    time.sleep(1)
    picture("1-side")
    size = on_main(lambda: w.frame().size.height)
    check("the page is as tall as the window", js("innerHeight") == size, (js("innerHeight"), size))
    left, right, middle = on_main(buttons)
    print("    system buttons:", left, right, middle, "| logo, header:", js("""JSON.stringify(['.brandbar img', '#sideBtn'].map(s => {
        const r = document.querySelector(s).getBoundingClientRect(); return [r.x, r.y + r.height / 2]; }))"""))
    check("the logo is beside the system buttons", js("document.querySelector('.brandbar img').getBoundingClientRect().x") > right + 4)
    click("#sideBtn")
    check("a button in the title bar answers a click", until(lambda: js("document.body.classList.contains('no-side')")))
    time.sleep(0.6)
    picture("2-no-side")
    check("without the side panel nothing lies under the system buttons", js("document.querySelector('#sideBtn').getBoundingClientRect().x") > right + 4)
    js("document.querySelector('#langBtn').click()")
    time.sleep(0.5)
    picture("3-language")
    check("no frame around a button that got the focus by itself", js("getComputedStyle(document.activeElement).outlineStyle") == "none" and js("document.activeElement.tagName") == "BUTTON")
    js("document.querySelector('#langDlg').close()")
    before = on_main(lambda: w.frame().size.width)
    win._js_api.maximize()
    check("a double click on the title bar zooms the window", until(lambda: on_main(lambda: w.frame().size.width) != before), before)
    on_main(lambda: w.toggleFullScreen_(None))
    check("full screen: no room left for hidden buttons", until(lambda: js("document.body.classList.contains('full')")))
    time.sleep(2)
    picture("4-full")
    on_main(lambda: w.toggleFullScreen_(None))
    check("the window comes back from full screen", until(lambda: not js("document.body.classList.contains('full')")) and on_main(lambda: w.toolbar() is not None))


def guarded(win):
    try:
        look(win)
    except Exception as e:
        check("no errors", False, repr(e))
    print("FAILED: " + ", ".join(bad) if bad else "All good", flush=True)
    os._exit(bool(bad))


real = webview.start
webview.start = lambda go, **kw: (threading.Thread(target=guarded, args=(webview.windows[0],), daemon=True).start(), real(go, **kw))
threading.Timer(150, lambda: (print("FAILED: too long", flush=True), os._exit(1))).start()
main.main()
