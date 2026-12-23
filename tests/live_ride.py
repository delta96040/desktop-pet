"""Runs the real app beside one real window: land on it, ride it, fall when it closes. About 13 seconds.

Made for GitHub's Windows computer, where nobody can watch. Exits with 1 if anything is wrong.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
os.environ["PETAPP_DATA"] = tempfile.mkdtemp()
Path(os.environ["PETAPP_DATA"], "settings.json").write_text(json.dumps(
    {"version": 2, "quiet": {"on": False}, "pets": {"tabby": {"out": True, "x": 420, "y": 250, "level": "Still"}}}))
TARGET = """
import sys
from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtCore import QTimer
app = QApplication([]); w = QWidget(); w.setWindowTitle("Pet test"); w.setGeometry(200, 300, 500, 250); w.show(); w.raise_()
QTimer.singleShot(6000, lambda: w.move(w.x() + 90, w.y() + 40))
QTimer.singleShot(9000, app.quit); app.exec()
"""
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from petapp.app import App
from petapp.platform import system

helper = subprocess.Popen([sys.executable, "-c", TARGET])
qt = QApplication([])
qt.setQuitOnLastWindowClosed(False)
system.start()
time.sleep(3)
app = App()
app.start()
pet, window = app.out["tabby"].pet, app.out["tabby"]
good, notes = [], {}


def check(name: str, passed: bool) -> None:
    good.append(passed)
    print("PASS" if passed else "FAIL", name, pet.body.state, pet.body.host, round(pet.body.x), round(pet.body.y),
          "| windows seen:", [(round(w.box.x), round(w.box.y), round(w.box.w), round(w.box.h)) for w in app.watcher.windows], flush=True)


def landed() -> None:
    notes["at"] = (pet.body.x, pet.body.y)
    check("stands on the window", pet.body.state == "ground" and pet.body.host is not None)
    check("the pet itself isn't counted as a window", int(window.winId()) not in {w.id for w in app.watcher.windows})
    pet.brain.do("sit", 60)


def rode() -> None:
    x, y = notes["at"]
    check("rides it", abs(pet.body.x - x - 90) < 3 and abs(pet.body.y - y - 40) < 3 and pet.body.host is not None)


def fell() -> None:
    check("falls when it closes", pet.body.state == "ground" and pet.body.host is None)
    if sys.platform != "win32":
        qt.quit()                                 # only press real keys where nobody is typing
        return
    press_shortcut()
    QTimer.singleShot(800, hidden)


def press_shortcut() -> None:
    import ctypes
    keys = (0x11, 0x12, 0x50)                     # Ctrl, Alt, P
    for k in keys:
        ctypes.windll.user32.keybd_event(k, 0, 0, 0)
    for k in reversed(keys):
        ctypes.windll.user32.keybd_event(k, 0, 2, 0)


def hidden() -> None:
    check("Ctrl+Alt+P hides it", not window.isVisible() and app.verdict.hidden == "asked")
    print("signals:", system.keys_pressed(), round(system.idle_seconds(), 1), system.front_app(), system.full_screen())
    qt.quit()


for at, what in ((2, landed), (5, rode), (8.5, fell)):
    QTimer.singleShot(int(at * 1000), what)
qt.exec()
helper.kill()
sys.exit(0 if len(good) == (5 if sys.platform == "win32" else 4) and all(good) else 1)
