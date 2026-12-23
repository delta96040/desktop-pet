"""Windows."""
import ctypes
from ctypes import wintypes

from petapp.platform.base import Item

user32 = ctypes.windll.user32
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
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


def popup(_items: list[Item], _x: float, _y: float) -> bool:
    return False
