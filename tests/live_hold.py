"""Does what a person does with the mouse: carries a pet to the sides, the top, the middle, and throws it. Uses the
real app on the real screen, but sends the mouse events only to the pet's own window. About a minute.

usage: live_hold.py folder [size of every pet, 0 to 100]
"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
os.environ["PETAPP_DATA"] = tempfile.mkdtemp()
Path(os.environ["PETAPP_DATA"], "settings.json").write_text(json.dumps(
    {"version": 2, "size": int(sys.argv[2]) if len(sys.argv) > 2 else 50, "quiet": {"on": False}, "pets": {"slime": {"out": True, "x": 700, "y": 900, "level": "Calm"}}}))
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication

from petapp.app import App
from petapp.platform import system

out, good = Path(sys.argv[1]), []
out.mkdir(parents=True, exist_ok=True)
qt = QApplication([])
qt.setQuitOnLastWindowClosed(False)
system.start()
system.idle_seconds = lambda: 0.0
app = App()
app.start()
w = app.out["slime"]
area = w.pet.world.screens[0]


def wait(secs: float, test=lambda: False) -> bool:
    end = time.monotonic() + secs
    while time.monotonic() < end:
        qt.processEvents()
        if test():
            return True
        time.sleep(0.004)
    return False


def mouse(kind, at: QPointF, down: bool) -> None:
    left, none = Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton
    qt.sendEvent(w, QMouseEvent(kind, at - QPointF(w.pos()), at, none if kind == QEvent.Type.MouseMove else left,
                                left if down else none, Qt.KeyboardModifier.NoModifier))


def carry(x: float, y: float, secs: float = 0.6, pause: bool = True) -> None:
    b = w.pet.body
    x0, y0 = b.x, b.y - 30
    mouse(QEvent.Type.MouseButtonPress, QPointF(x0, y0), True)
    for i in range(1, 31):
        wait(secs / 30)
        mouse(QEvent.Type.MouseMove, QPointF(x0 + (x - x0) * i / 30, y0 + (y - 30 - y0) * i / 30), True)
    if pause:
        wait(0.2)
        mouse(QEvent.Type.MouseMove, QPointF(x, y - 30), True)
    mouse(QEvent.Type.MouseButtonRelease, QPointF(x, y - 30), False)


def check(name: str, state: str, secs: float, also=lambda: True) -> None:
    ok = wait(secs, lambda: w.pet.body.state == state) and also()
    wait(0.15)
    w.grab().save(str(out / f"hold-{len(good)}.png"))
    b = w.pet.body
    good.append(ok)
    print("PASS" if ok else "FAIL", name, f"{b.state} at {b.x:.0f}, {b.y:.0f}", w.pet.player.name, flush=True)


wait(2.0)
carry(area.x + 8, area.bottom - 300)
check("let go at the left side, it climbs", "wall", 0.6)
carry(area.right - 20, area.bottom - 400)
check("let go at the right side, it climbs", "wall", 0.6)
carry(area.x + area.w * 0.3, area.y + 40)
check("let go at the top, it hangs", "hang", 0.6)
carry(area.right - 420, area.bottom - 450, 0.25, pause=False)
check("thrown at the side, it catches on", "wall", 1.5, lambda: w.pet.side == -1)
carry(area.x + 160, area.bottom - 60)
check("let go in the middle, it lands", "ground", 2)
check("and soon climbs by itself", "wall", 20)
check("all the way up, then hangs", "hang", 30)
app.send_home("slime")
sys.exit(0 if all(good) and len(good) == 7 else 1)
