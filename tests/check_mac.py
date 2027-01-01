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
    print("    system buttons:", left, right, middle, "| panel button, model:", js("""JSON.stringify(['#sideBtn', '#modelBtn'].map(s => {
        const r = document.querySelector(s).getBoundingClientRect(); return [r.x, r.y + r.height / 2]; }))"""))
    place = "JSON.stringify((r => [r.x, r.y + r.height / 2])(document.querySelector('#sideBtn').getBoundingClientRect()))"
    spot = json.loads(js(place))
    check("nothing cuts the panel's button off", js("document.querySelector('#sideBtn').parentElement === document.body"))
    check("the panel's button is right after the system buttons", right + 4 < spot[0] < right + 30 and abs(spot[1] - middle) <= 2, (spot, right, middle))
    click("#sideBtn")
    check("a button in the title bar answers a click", until(lambda: js("document.body.classList.contains('no-side')")))
    time.sleep(0.6)
    picture("2-no-side")
    check("the panel's button stays in its place without the panel", json.loads(js(place)) == spot and js("document.querySelector('#showNew').getBoundingClientRect().x") > spot[0] + 28, js(place))
    js("document.querySelector('#langBtn').click()")
    time.sleep(0.5)
    picture("3-language")
    check("no frame around a button that got the focus by itself", js("getComputedStyle(document.activeElement).outlineStyle") == "none" and js("document.activeElement.tagName") == "BUTTON")
    js("document.querySelector('#langDlg').close()")

    def pull(selector, twice=False):  # with the real mouse, like a person
        import Quartz
        x, y = json.loads(js(f"(r => JSON.stringify([r.x + r.width / 2, r.y + r.height / 2]))(document.querySelector('{selector}').getBoundingClientRect())"))
        f, top = on_main(w.frame), on_main(lambda: AppKit.NSScreen.screens()[0].frame().size.height)
        x, y = f.origin.x + x, top - f.origin.y - f.size.height + y
        steps = [(Quartz.kCGEventMouseMoved, 0), (Quartz.kCGEventLeftMouseDown, 0)] + [(Quartz.kCGEventLeftMouseDragged, i * 4) for i in range(1, 16)] + [(Quartz.kCGEventLeftMouseUp, 60)]
        if twice:
            steps = [(kind, n) for n in (1, 2) for kind in (Quartz.kCGEventLeftMouseDown, Quartz.kCGEventLeftMouseUp)]
        for kind, d in steps:
            e = Quartz.CGEventCreateMouseEvent(None, kind, (x, y) if twice else (x + d, y + d / 2), Quartz.kCGMouseButtonLeft)
            if twice:
                Quartz.CGEventSetIntegerValueField(e, Quartz.kCGMouseEventClickState, d)
            Quartz.CGEventPost(Quartz.kCGHIDEventTap, e)
            time.sleep(0.05 if d else 0.3)
        time.sleep(0.5)
        g = on_main(w.frame)
        return g.origin.x - f.origin.x, f.origin.y - g.origin.y
    def noise(e):  # a MacBook's trackpad sends its own events while it is pressed, so the press is not the last one
        for _ in range(3):
            AppKit.NSApp.postEvent_atStart_(AppKit.NSEvent.otherEventWithType_location_modifierFlags_timestamp_windowNumber_context_subtype_data1_data2_(
                AppKit.NSEventTypeApplicationDefined, AppKit.NSMakePoint(0, 0), 0, 0, 0, None, 0, 0, 0), False)
        return e
    extra = on_main(lambda: AppKit.NSEvent.addLocalMonitorForEventsMatchingMask_handler_(AppKit.NSEventMaskLeftMouseDown | AppKit.NSEventMaskLeftMouseDragged, noise))
    on_main(lambda: (AppKit.NSApp.activateIgnoringOtherApps_(True), w.setFrame_display_(AppKit.NSMakeRect(40, 60, 900, 600), True)))
    time.sleep(0.7)
    moved = pull("#sysmon")
    check("the window moves when the title bar is pulled", moved[0] > 20, moved)
    js("document.body.classList.contains('no-side') && document.querySelector('#sideBtn').click()")
    time.sleep(0.6)
    moved = pull(".brandbar")
    check("the window moves when the top of the side panel is pulled", moved[0] > 20, moved)
    was = on_main(w.frame)
    pull("#modelBtn")
    check("a button in the title bar does not move the window", on_main(w.frame) == was)
    js("closeModelMenu?.()") if js("typeof closeModelMenu === 'function'") else js("document.body.click()")
    on_main(lambda: AppKit.NSEvent.removeMonitor_(extra))
    before = on_main(lambda: w.frame().size.width)
    pull("#sysmon", twice=True)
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
