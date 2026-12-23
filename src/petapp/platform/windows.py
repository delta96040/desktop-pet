"""Windows."""
import ctypes
from ctypes import wintypes

from PySide6.QtGui import QGuiApplication

from petapp.engine.world import Rect, Window
from petapp.platform.base import Item

user32, dwm = ctypes.windll.user32, ctypes.windll.dwmapi
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
dwm.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
_Each = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
user32.EnumWindows.argtypes = [_Each, wintypes.LPARAM]
CLOAKED, REAL_EDGES = 14, 9
EXSTYLE, TRANSPARENT, TOOL, NOACTIVATE = -20, 0x20, 0x80, 0x08000000
SPI_GETCLIENTAREAANIMATION = 0x1042


def start() -> None:
    """Tool windows have no taskbar button, so there is nothing to do."""


def float_on_top(handle: int) -> None:
    user32.SetWindowLongPtrW(handle, EXSTYLE, user32.GetWindowLongPtrW(handle, EXSTYLE) | NOACTIVATE | TOOL)


def pass_clicks(handle: int, on: bool) -> None:
    style = user32.GetWindowLongPtrW(handle, EXSTYLE)
    user32.SetWindowLongPtrW(handle, EXSTYLE, style | TRANSPARENT if on else style & ~TRANSPARENT)


def reduce_motion() -> bool:
    animations = wintypes.BOOL(True)
    user32.SystemParametersInfoW(SPI_GETCLIENTAREAANIMATION, 0, ctypes.byref(animations), 0)
    return not animations.value


def _to_points(r: wintypes.RECT) -> Rect:
    """Windows reports real pixels. Qt places windows in scaled points, screen by screen."""
    cx, cy = (r.left + r.right) / 2, (r.top + r.bottom) / 2
    for s in QGuiApplication.screens():
        g, k = s.geometry(), s.devicePixelRatio()
        if g.x() <= cx < g.x() + g.width() * k and g.y() <= cy < g.y() + g.height() * k:
            return Rect(g.x() + (r.left - g.x()) / k, g.y() + (r.top - g.y()) / k,
                        (r.right - r.left) / k, (r.bottom - r.top) / k)
    return Rect(r.left, r.top, r.right - r.left, r.bottom - r.top)


def windows() -> list[Window]:
    """Only place and kind are read. A title's length shows it's a real window; the title isn't read."""
    out: list[Window] = []

    def each(h, _):
        if not user32.IsWindowVisible(h) or user32.IsIconic(h):
            return True
        hidden, r = wintypes.DWORD(), wintypes.RECT()
        dwm.DwmGetWindowAttribute(h, CLOAKED, ctypes.byref(hidden), 4)
        if hidden.value or user32.GetWindowLongPtrW(h, EXSTYLE) & TOOL or not user32.GetWindowTextLengthW(h):
            return True
        if dwm.DwmGetWindowAttribute(h, REAL_EDGES, ctypes.byref(r), ctypes.sizeof(r)) == 0:
            box = _to_points(r)
            if box.w > 150 and box.h > 80:
                out.append(Window(h, box))
        return True

    user32.EnumWindows(_Each(each), 0)
    return out


def button_down() -> bool:
    return bool(user32.GetAsyncKeyState(1) & 0x8000)


def popup(_items: list[Item], _x: float, _y: float) -> bool:
    return False
