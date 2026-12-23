"""Mac."""
import ctypes

import AppKit
import objc
import Quartz

from petapp.engine.world import Rect, Window
from petapp.platform.base import Item


def start() -> None:
    AppKit.NSApp.setActivationPolicy_(AppKit.NSApplicationActivationPolicyAccessory)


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
