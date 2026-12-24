"""Mac."""
import ctypes
import ctypes.util
import sys
from collections.abc import Callable
from pathlib import Path

import AppKit
import objc
import Quartz

from petapp.engine.world import Rect, Window
from petapp.platform.base import Item, Keys


USUAL_APPS = ["com.apple.iWork.Keynote", "us.zoom.xos"]
HIDE_KEYS = Keys(35, 1 << 8 | 1 << 11, "⌥⌘P")
MODS = [("MetaModifier", 1 << 12, "⌃"), ("AltModifier", 1 << 11, "⌥"), ("ShiftModifier", 1 << 9, "⇧"), ("ControlModifier", 1 << 8, "⌘")]
JOIN = ""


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


_WIDGETS = Quartz.CGWindowLevelForKey(Quartz.kCGDesktopIconWindowLevelKey) + 2      # just in front of the desktop icons
_RIM = 8                                          # empty space round each widget


def windows() -> list[Window]:
    """Only number, layer and place are read. Names would need a permission, and aren't wanted.
    Widgets on the desktop count too. They come last, as they are behind everything else."""
    found = Quartz.CGWindowListCopyWindowInfo(
        Quartz.kCGWindowListOptionOnScreenOnly, 0)
    out, widgets = [], []
    for w in found or ():
        b = w["kCGWindowBounds"]
        if w["kCGWindowLayer"] == _WIDGETS and w["kCGWindowAlpha"] > 0 and b["Width"] > 100:
            widgets.append(Window(int(w["kCGWindowNumber"]), Rect(b["X"] + _RIM, b["Y"] + _RIM, b["Width"] - 2 * _RIM, b["Height"] - 2 * _RIM)))
        elif w["kCGWindowLayer"] == 0 and w["kCGWindowAlpha"] > 0 and b["Width"] > 150 and b["Height"] > 80:
            out.append(Window(int(w["kCGWindowNumber"]), Rect(b["X"], b["Y"], b["Width"], b["Height"])))
    return out + widgets


def menu_bar_hides() -> bool:
    """Whether the menu bar stays out of sight until the pointer goes there."""
    return bool(AppKit.NSUserDefaults.standardUserDefaults().boolForKey_("_HIHideMenuBar"))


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
_KEYBOARD, _HOTKEY_PRESSED = 0x6B657962, 5
_hotkey: dict = {}


def hide_hotkey(pressed: Callable[[], None], keys: Keys) -> bool:
    """The system tells us about this one shortcut only. We see no other keys."""
    if not _hotkey:
        _listen()
    _hotkey["pressed"] = pressed
    carbon, ref = _hotkey["carbon"], ctypes.c_void_p()
    if old := _hotkey.pop("ref", None):
        carbon.UnregisterEventHotKey(old)
    if carbon.RegisterEventHotKey(keys.code, keys.mods, _KeyID(0x70657473, 1), carbon.GetApplicationEventTarget(), 0, ctypes.byref(ref)):
        return False
    _hotkey["ref"] = ref
    return True


def _listen() -> None:
    carbon = ctypes.CDLL(ctypes.util.find_library("Carbon"))
    handler_type = ctypes.CFUNCTYPE(ctypes.c_int32, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)
    carbon.GetApplicationEventTarget.restype = ctypes.c_void_p
    carbon.InstallEventHandler.argtypes = [ctypes.c_void_p, handler_type, ctypes.c_ulong,
                                           ctypes.POINTER(_EventKind), ctypes.c_void_p, ctypes.c_void_p]
    carbon.RegisterEventHotKey.argtypes = [ctypes.c_uint32, ctypes.c_uint32, _KeyID, ctypes.c_void_p,
                                           ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)]
    carbon.UnregisterEventHotKey.argtypes = [ctypes.c_void_p]

    def heard(_call, _event, _data) -> int:
        _hotkey["pressed"]()
        return 0

    handler, kind = handler_type(heard), _EventKind(_KEYBOARD, _HOTKEY_PRESSED)
    _kept.extend((carbon, handler))
    carbon.InstallEventHandler(carbon.GetApplicationEventTarget(), handler, 1, ctypes.byref(kind), None, None)
    _hotkey["carbon"] = carbon


# --- for the settings ---
_sounds: dict[Path, object] = {}


def play(sound: Path) -> None:
    if sound not in _sounds:
        _sounds[sound] = AppKit.NSSound.alloc().initWithContentsOfFile_byReference_(str(sound), True)
    if s := _sounds[sound]:
        s.stop()
        s.play()


def running_apps() -> list[tuple[str, str]]:
    """Apps with a Dock icon, by id and name."""
    found = {}
    for a in AppKit.NSWorkspace.sharedWorkspace().runningApplications():
        if a.activationPolicy() == AppKit.NSApplicationActivationPolicyRegular and a.bundleIdentifier():
            found[str(a.bundleIdentifier())] = str(a.localizedName() or a.bundleIdentifier()).strip("\u200e")
    return sorted(found.items(), key=lambda x: x[1].casefold())


_NAMES = {"com.apple.iWork.Keynote": "Keynote", "us.zoom.xos": "Zoom"}


def app_name(app: str) -> str:
    url = AppKit.NSWorkspace.sharedWorkspace().URLForApplicationWithBundleIdentifier_(app)
    return Path(str(url.path())).stem if url else _NAMES.get(app, app.rsplit(".", 1)[-1].capitalize())


def _login_item():
    """Only the packaged app can open at login. Uses Apple's own switch, seen in System Settings, Login Items."""
    if not getattr(sys, "frozen", False):
        return None
    try:
        objc.loadBundle("ServiceManagement", {}, bundle_path="/System/Library/Frameworks/ServiceManagement.framework", scan_classes=False)
        return objc.lookUpClass("SMAppService").mainAppService()
    except (ImportError, objc.error):
        return None


def at_login() -> bool | None:
    item = _login_item()
    return None if item is None else item.status() == 1


def set_at_login(on: bool) -> bool:
    item = _login_item()
    if item is None:
        return False
    done = item.registerAndReturnError_(None) if on else item.unregisterAndReturnError_(None)
    return bool(done[0] if isinstance(done, tuple) else done)


class _Chosen(AppKit.NSObject):
    """Remembers which line was picked, so it runs after the menu has closed."""

    def initWithItems_(self, items):
        self = objc.super(_Chosen, self).init()
        self.items, self.picked = items, None
        return self

    def pick_(self, sender):
        self.picked = self.items[sender.tag()]


def _menu(items, chosen, every: list[Item]) -> AppKit.NSMenu:
    menu = AppKit.NSMenu.alloc().init()
    menu.setAutoenablesItems_(False)
    for item in items:
        i = every.index(item)
        if item.more:
            line = AppKit.NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(item.text, None, "")
            line.setSubmenu_(_menu(item.more, chosen, every))
            menu.addItem_(line)
        elif not item.text:
            menu.addItem_(AppKit.NSMenuItem.separatorItem())
        elif item.action is None:
            menu.addItem_(AppKit.NSMenuItem.sectionHeaderWithTitle_(item.text))
        else:
            line = AppKit.NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(item.text, "pick:", "")
            line.setTarget_(chosen)
            line.setTag_(i)
            line.setState_(int(item.ticked))
            menu.addItem_(line)
    return menu


def popup(items: list[Item], x: float, y: float) -> bool:
    every = [i for item in items for i in (item, *item.more)]
    chosen = _Chosen.alloc().initWithItems_(every)
    menu = _menu(items, chosen, every)
    tall = AppKit.NSScreen.screens()[0].frame().size.height   # Cocoa counts from the bottom
    menu.popUpMenuPositioningItem_atLocation_inView_(None, (x, tall - y), None)
    if chosen.picked:
        chosen.picked.action()
    return True
