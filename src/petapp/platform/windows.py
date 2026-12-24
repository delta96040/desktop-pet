"""Windows."""
import ctypes
import sys
import winreg
import winsound
from collections.abc import Callable
from ctypes import wintypes
from pathlib import Path, PureWindowsPath

from PySide6.QtCore import QAbstractNativeEventFilter
from PySide6.QtGui import QGuiApplication

from petapp.engine.world import Rect, Window
from petapp.platform.base import Item, Keys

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


USUAL_APPS = ["powerpnt.exe", "zoom.exe"]
HIDE_KEYS = Keys(ord("P"), 1 | 2, "Ctrl+Alt+P")
MODS = [("ControlModifier", 2, "Ctrl"), ("AltModifier", 1, "Alt"), ("ShiftModifier", 4, "Shift"), ("MetaModifier", 8, "Win")]
JOIN = "+"


def start() -> None:
    """Tool windows have no taskbar button, so there is nothing to do."""


def come_forward() -> None:
    """Qt has already brought the window forward."""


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


def menu_bar_hides() -> bool:
    return False                                  # there is none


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


# --- staying quiet ---
class _LastInput(ctypes.Structure):
    _fields_ = [("size", wintypes.UINT), ("tick", wintypes.DWORD)]


class _Monitor(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("all", wintypes.RECT), ("work", wintypes.RECT), ("flags", wintypes.DWORD)]


kernel32, shell32 = ctypes.windll.kernel32, ctypes.windll.shell32
user32.GetForegroundWindow.restype = wintypes.HWND
user32.MonitorFromWindow.argtypes, user32.MonitorFromWindow.restype = [wintypes.HWND, wintypes.DWORD], wintypes.HMONITOR
user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(_Monitor)]
user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
kernel32.GetTickCount.restype = wintypes.DWORD
kernel32.OpenProcess.argtypes, kernel32.OpenProcess.restype = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD], wintypes.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
BUSY_STATES = (2, 3, 4)                                 # full-screen app, full-screen game, presentation
DESKTOP_KINDS = ("Progman", "WorkerW", "Shell_TrayWnd")
_typing = {"tick": 0, "at": (0, 0), "count": 0}


def _last_input() -> int:
    info = _LastInput(ctypes.sizeof(_LastInput))
    user32.GetLastInputInfo(ctypes.byref(info))
    return info.tick


def keys_pressed() -> int:
    """Windows has no plain key count, and watching keys would look like spying.
    Something was pressed, yet the mouse stayed still: that is counted as typing."""
    tick, at = _last_input(), wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(at))
    place = (at.x, at.y)
    if tick != _typing["tick"] and place == _typing["at"] and not button_down():
        _typing["count"] += 1
    _typing["tick"], _typing["at"] = tick, place
    return _typing["count"]


def idle_seconds() -> float:
    return ((kernel32.GetTickCount() - _last_input()) & 0xFFFFFFFF) / 1000


def front_app() -> str:
    return _program(user32.GetForegroundWindow())


def _program(window: int) -> str:
    """The program's file name, such as zoom.exe."""
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(window, ctypes.byref(pid))
    process = kernel32.OpenProcess(0x1000, False, pid.value)   # may ask its name, nothing more
    if not process:
        return ""
    size = wintypes.DWORD(1024)
    path = ctypes.create_unicode_buffer(size.value)
    found = kernel32.QueryFullProcessImageNameW(process, 0, path, ctypes.byref(size))
    kernel32.CloseHandle(process)
    return PureWindowsPath(path.value).name.lower() if found else ""


def full_screen() -> bool:
    state = ctypes.c_int(0)
    if shell32.SHQueryUserNotificationState(ctypes.byref(state)) == 0 and state.value in BUSY_STATES:
        return True
    front, kind = user32.GetForegroundWindow(), ctypes.create_unicode_buffer(64)
    if not front or (user32.GetClassNameW(front, kind, 64) and kind.value in DESKTOP_KINDS):
        return False
    r, m = wintypes.RECT(), _Monitor(ctypes.sizeof(_Monitor))
    user32.GetWindowRect(front, ctypes.byref(r))
    user32.GetMonitorInfoW(user32.MonitorFromWindow(front, 2), ctypes.byref(m))
    a = m.all
    # A maximised window sticks out past the screen, but leaves the taskbar's strip free
    return (r.left, r.top, r.right, r.bottom) == (a.left, a.top, a.right, a.bottom)


class _HotkeyFilter(QAbstractNativeEventFilter):
    def __init__(self, pressed: Callable[[], None]) -> None:
        super().__init__()
        self.pressed = pressed

    def nativeEventFilter(self, _kind, message):
        if wintypes.MSG.from_address(int(message)).message == WM_HOTKEY:
            self.pressed()
        return False, 0


_kept: list = []
WM_HOTKEY, ONCE = 0x0312, 0x4000


def hide_hotkey(pressed: Callable[[], None], keys: Keys) -> bool:
    """Windows tells us about this one shortcut only. We see no other keys."""
    if _kept:
        _kept[0].pressed = pressed
        user32.UnregisterHotKey(None, 1)
    else:
        _kept.append(_HotkeyFilter(pressed))
        QGuiApplication.instance().installNativeEventFilter(_kept[0])
    return bool(user32.RegisterHotKey(None, 1, keys.mods | ONCE, keys.code))


# --- for the settings ---
def play(sound: Path) -> None:
    try:
        winsound.PlaySound(str(sound), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
    except RuntimeError:                                 # no sound device
        pass


def app_name(app: str) -> str:
    known = {"powerpnt.exe": "PowerPoint", "zoom.exe": "Zoom"}
    return known.get(app) or app.removesuffix(".exe").capitalize()


def running_apps() -> list[tuple[str, str]]:
    found = {app: app_name(app) for w in windows() if (app := _program(w.id))}
    return sorted(found.items(), key=lambda x: x[1].casefold())


RUN, ENTRY = r"Software\Microsoft\Windows\CurrentVersion\Run", "AnyPets"


def at_login() -> bool | None:
    """Uses the user's own list of programs, seen in Settings, Apps, Startup."""
    if not getattr(sys, "frozen", False):
        return None
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN) as k:
            return winreg.QueryValueEx(k, ENTRY)[0] == f'"{sys.executable}"'
    except OSError:
        return False


def set_at_login(on: bool) -> bool:
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN) as k:
            if on:
                winreg.SetValueEx(k, ENTRY, 0, winreg.REG_SZ, f'"{sys.executable}"')
            else:
                winreg.DeleteValue(k, ENTRY)
        return True
    except FileNotFoundError:                            # wasn't there anyway
        return not on
    except OSError:
        return False


def popup(_items: list[Item], _x: float, _y: float) -> bool:
    return False
