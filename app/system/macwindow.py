"""macOS: the page takes the whole window and the close, minimize and zoom buttons lie over its top left corner."""
import threading

_keep = []  # observers live as long as the window
zones = {"bars": [], "busy": []}  # [x, y, width, height] on the page: what moves the window, and the buttons inside it


def unite(win):
    """Called on the main thread, before the window is shown."""
    import AppKit
    w = win.native
    w.setStyleMask_(w.styleMask() | AppKit.NSWindowStyleMaskFullSizeContentView)
    w.setTitlebarAppearsTransparent_(True)
    w.setTitleVisibility_(AppKit.NSWindowTitleHidden)
    try:  # pywebview paints the title bar
        w.contentView().superview().subviews().lastObject().setBackgroundColor_(AppKit.NSColor.clearColor())
    except AttributeError:
        pass
    bar = AppKit.NSToolbar.alloc().initWithIdentifier_("efia")  # empty: it makes the title bar as tall as our header

    def taller():
        w.setToolbar_(bar)
        if w.respondsToSelector_("setToolbarStyle:"):  # macOS 11+
            w.setToolbarStyle_(3)  # unified
            w.setTitlebarSeparatorStyle_(1)  # none
    taller()

    def page(full):  # not on the main thread: it would wait for itself
        threading.Thread(target=win.evaluate_js, args=(f"document.body.classList.toggle('full', {str(full).lower()})",), daemon=True).start()

    def enter(_):  # in full screen the buttons are hidden and the toolbar would be an empty strip
        w.setToolbar_(None)
        page(True)

    def leave(_):
        taller()
        page(False)
    center = AppKit.NSNotificationCenter.defaultCenter()
    for name, do in ((AppKit.NSWindowWillEnterFullScreenNotification, enter), (AppKit.NSWindowDidExitFullScreenNotification, leave)):
        _keep.append(center.addObserverForName_object_queue_usingBlock_(name, w, None, do))

    def at(name, e):
        p = e.locationInWindow()
        x, y = p.x, w.frame().size.height - p.y
        return any(l <= x < l + wide and t <= y < t + tall for l, t, wide, tall in zones[name])

    def mouse(e):  # right here, while the press is being handled: asked by the page a moment later, a trackpad has sent other events
        if e.window() != w or w.styleMask() & AppKit.NSWindowStyleMaskFullScreen or not at("bars", e) or at("busy", e):
            return e
        if e.clickCount() == 2:
            w.performZoom_(None)
            return None
        w.performWindowDragWithEvent_(e)
        return e
    _keep.append(AppKit.NSEvent.addLocalMonitorForEventsMatchingMask_handler_(AppKit.NSEventMaskLeftMouseDown, mouse))
