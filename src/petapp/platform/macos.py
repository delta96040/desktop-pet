"""Mac."""
import ctypes
import ctypes.util
from collections.abc import Callable

import AppKit
import objc
import Quartz

from petapp.engine.world import Rect, Window
from petapp.platform.base import Item


USUAL_APPS = ["com.apple.iWork.Keynote", "us.zoom.xos"]
HIDE_KEYS = "⌥⌘P"


def start() -> None:
    AppKit.NSApp.setActivationPolicy_(AppKit.NSApplicationActivationPolicyAccessory)


def come_forward() -> None:
    AppKit.NSApp.activateIgnoringOtherApps_(True)


def _window(handle: int):
    return objc.objc_object(c_void_p=ctypes.c_void_p(handle)).window()


def float_on_top(handle: int) -> None:
    w = _window(handle)
    w.setLevel_(AppKit.NSStatusWindowLevel)
    w.setCollectionBehavior_(AppKit.NSWindowCollectionBehaviorCanJoinAllSpaces
                             | AppKit.NSWindowCollectionBehaviorStationary
                             | AppKit.NSWindowCollectionBehaviorIgnoresCycle)
    w.setHidesOnDeactivate_(False)
    w.setHasShadow_(False)


def pass_clicks(handle: int, on: bool) -> None:
    _window(handle).setIgnoresMouseEvents_(on)


def reduce_motion() -> bool:
    return bool(AppKit.NSWorkspace.sharedWorkspace().accessibilityDisplayShouldReduceMotion())


def windows() -> list[Window]:
    """Only number, layer and place are read. Names would need a permission, and aren't wanted."""
    found = Quartz.CGWindowListCopyWindowInfo(
        Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements, 0)
    out = []
    for w in found or ():
        b = w["kCGWindowBounds"]
        if w["kCGWindowLayer"] == 0 and w["kCGWindowAlpha"] > 0 and b["Width"] > 150 and b["Height"] > 80:
            out.append(Window(int(w["kCGWindowNumber"]), Rect(b["X"], b["Y"], b["Width"], b["Height"])))
    return out


def button_down() -> bool:
    return bool(AppKit.NSEvent.pressedMouseButtons() & 1)


# --- staying quiet: none of this needs a permission ---
_SESSION = Quartz.kCGEventSourceStateCombinedSessionState


def keys_pressed() -> int:
    return Quartz.CGEventSourceCounterForEventType(_SESSION, Quartz.kCGEventKeyDown)


def idle_seconds() -> float:
    return Quartz.CGEventSourceSecondsSinceLastEventType(_SESSION, Quartz.kCGAnyInputEventType)


def front_app() -> str:
    app = AppKit.NSWorkspace.sharedWorkspace().frontmostApplication()
    return str(app.bundleIdentifier() or "") if app else ""


_spaces: dict = {}
try:
    # Read only. No public call tells a full-screen app from an enlarged window.
    objc.loadBundleFunctions(
        AppKit.NSBundle.bundleWithPath_("/System/Library/PrivateFrameworks/SkyLight.framework"), _spaces,
        [("SLSMainConnectionID", b"i"),
         ("SLSCopyManagedDisplaySpaces", b"@i", "", {"retval": {"already_cfretained": True}})])
except Exception:  # a future macOS may drop it, and pets must still work
    _spaces.clear()
_FULL_SCREEN_SPACE = 4


def full_screen() -> bool:
    try:
        with objc.autorelease_pool():             # hand the memory back at once
            shown = _spaces["SLSCopyManagedDisplaySpaces"](_spaces["SLSMainConnectionID"]())
            return any(d["Current Space"]["type"] == _FULL_SCREEN_SPACE for d in shown)
    except (KeyError, TypeError):
        return _fills_a_screen()


def _fills_a_screen() -> bool:
    """The simpler check: does the front window reach every edge below the notch?"""
    front = next(iter(windows()), None)
    if front is None:
        return False
    first = AppKit.NSScreen.screens()[0].frame().size.height
    for s in AppKit.NSScreen.screens():
        f, notch = s.frame(), s.safeAreaInsets().top
        top = first - f.origin.y - f.size.height
        b = front.box
        if (b.x <= f.origin.x and b.right >= f.origin.x + f.size.width
                and b.y <= top + notch + 1 and b.bottom >= top + f.size.height):
            return True
    return False


class _KeyID(ctypes.Structure):
    _fields_ = [("signature", ctypes.c_uint32), ("id", ctypes.c_uint32)]


class _EventKind(ctypes.Structure):
    _fields_ = [("group", ctypes.c_uint32), ("kind", ctypes.c_uint32)]


_kept: list = []  # callbacks must outlive this function, or the app crashes when the key is pressed
_KEYBOARD, _HOTKEY_PRESSED, _P_KEY, _CMD, _OPTION = 0x6B657962, 5, 35, 1 << 8, 1 << 11


def hide_hotkey(pressed: Callable[[], None]) -> bool:
    """The system tells us about this one shortcut only. We see no other keys."""
    carbon = ctypes.CDLL(ctypes.util.find_library("Carbon"))
    handler_type = ctypes.CFUNCTYPE(ctypes.c_int32, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)
    carbon.GetApplicationEventTarget.restype = ctypes.c_void_p
    carbon.InstallEventHandler.argtypes = [ctypes.c_void_p, handler_type, ctypes.c_ulong,
                                           ctypes.POINTER(_EventKind), ctypes.c_void_p, ctypes.c_void_p]
    carbon.RegisterEventHotKey.argtypes = [ctypes.c_uint32, ctypes.c_uint32, _KeyID, ctypes.c_void_p,
                                           ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)]

    def heard(_call, _event, _data) -> int:
        pressed()
        return 0

    handler, kind, ref = handler_type(heard), _EventKind(_KEYBOARD, _HOTKEY_PRESSED), ctypes.c_void_p()
    target = carbon.GetApplicationEventTarget()
    _kept.extend((carbon, handler, ref))
    return (carbon.InstallEventHandler(target, handler, 1, ctypes.byref(kind), None, None) == 0
            and carbon.RegisterEventHotKey(_P_KEY, _CMD | _OPTION, _KeyID(0x70657473, 1), target, 0,
                                           ctypes.byref(ref)) == 0)


class _Chosen(AppKit.NSObject):
    """Remembers which line was picked, so it runs after the menu has closed."""

    def initWithItems_(self, items):
        self = objc.super(_Chosen, self).init()
        self.items, self.picked = items, None
        return self

    def pick_(self, sender):
        self.picked = self.items[sender.tag()]


def popup(items: list[Item], x: float, y: float) -> bool:
    menu = AppKit.NSMenu.alloc().init()
    menu.setAutoenablesItems_(False)
    chosen = _Chosen.alloc().initWithItems_(items)
    for i, item in enumerate(items):
        if not item.text:
            menu.addItem_(AppKit.NSMenuItem.separatorItem())
        elif item.action is None:
            menu.addItem_(AppKit.NSMenuItem.sectionHeaderWithTitle_(item.text))
        else:
            line = AppKit.NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(item.text, "pick:", "")
            line.setTarget_(chosen)
            line.setTag_(i)
            line.setState_(int(item.ticked))
            menu.addItem_(line)
    tall = AppKit.NSScreen.screens()[0].frame().size.height   # Cocoa counts from the bottom
    menu.popUpMenuPositioningItem_atLocation_inView_(None, (x, tall - y), None)
    if chosen.picked:
        chosen.picked.action()
    return True
