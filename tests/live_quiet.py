"""Checks the real quiet signals on this Mac in about 8 seconds. Presses no keys and moves nothing.

The hide shortcut is tested by handing our own app the message the system would send it.
"""
import ctypes
import json
import os
import resource
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
os.environ["PETAPP_DATA"] = tempfile.mkdtemp()
Path(os.environ["PETAPP_DATA"], "settings.json").write_text(json.dumps({"version": 2, "pets": {"tabby": {"out": True}}}))
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from petapp.app import App
from petapp.platform import system
from petapp.platform.macos import _HOTKEY_PRESSED, _KEYBOARD

qt = QApplication([])
qt.setQuitOnLastWindowClosed(False)
system.start()
registered = []
real = system.hide_hotkey
system.hide_hotkey = lambda pressed, keys: registered.append(real(pressed, keys))
good = []


def check(name: str, passed: bool, detail: object = "") -> None:
    good.append(passed)
    print("PASS" if passed else "FAIL", name, detail, flush=True)


for name in ("keys_pressed", "idle_seconds", "front_app", "full_screen"):
    call, t = getattr(system, name), time.perf_counter()
    for _ in range(300):
        call()
    print(f"  {name}: {(time.perf_counter() - t) / 300 * 1000:.3f} ms each")
before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
for _ in range(5000):
    system.full_screen()
check("asking about full screen leaks no memory", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - before < 6e6)

app = App()
app.start()
out = lambda: app.out["tabby"].isVisible()


def shortcut() -> None:
    carbon = ctypes.CDLL(ctypes.util.find_library("Carbon"))
    event = ctypes.c_void_p()
    carbon.CreateEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_double, ctypes.c_uint32, ctypes.c_void_p]
    carbon.CreateEvent(None, _KEYBOARD, _HOTKEY_PRESSED, 0.0, 0, ctypes.byref(event))
    carbon.GetApplicationEventTarget.restype = ctypes.c_void_p
    carbon.SendEventToEventTarget.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    carbon.SendEventToEventTarget(event, carbon.GetApplicationEventTarget())


def one() -> None:
    full = system.full_screen()
    check("hidden exactly when an app fills the screen", out() is not full, f"full screen: {full}")
    app.switch_quiet(False)


def two() -> None:
    check("with Stay quiet off, it is out everywhere", out())
    check("the shortcut could be registered", registered == [True])
    shortcut()
    check("the shortcut hides it", not out())
    shortcut()
    check("and brings it back", out())


for at, what in ((1.5, one), (3, two), (4, qt.quit)):
    QTimer.singleShot(int(at * 1000), what)
qt.exec()
app.send_home("tabby")
sys.exit(0 if all(good) and len(good) == 6 else 1)
