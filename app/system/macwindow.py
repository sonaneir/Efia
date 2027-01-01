"""macOS: the page takes the whole window and the close, minimize and zoom buttons lie over its top left corner."""
import threading

_keep = []  # observers live as long as the window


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


def drag(win):
    """Moves the window with the mouse button that is down now."""
    import AppKit
    from PyObjCTools import AppHelper

    def go():
        e = AppKit.NSApp.currentEvent()
        if e is not None and e.type() in (AppKit.NSEventTypeLeftMouseDown, AppKit.NSEventTypeLeftMouseDragged):
            win.native.performWindowDragWithEvent_(e)
    AppHelper.callAfter(go)


def zoom(win):
    from PyObjCTools import AppHelper
    AppHelper.callAfter(win.native.performZoom_, None)
