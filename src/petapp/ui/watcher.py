"""Keeps the pets' picture of the desktop up to date, looking no more often than it needs to."""
import time
from collections.abc import Callable, Iterable

from PySide6.QtCore import QObject, Qt, QTimer
from PySide6.QtGui import QGuiApplication

from petapp.engine.pet import Pet
from petapp.engine.world import Rect, Window, World
from petapp.platform import system

FAST = 0.008          # a window is being dragged
FALLING = 0.095       # about to land on something
RIDING = 0.2          # on a window that isn't moving
SEEKING = 0.5         # on the floor, off to climb something
NEVER = float("inf")  # sitting or walking on the floor: windows make no difference
TICK = 0.1            # how often to ask the pets what they need. Costs almost nothing
PRESSED_FOR = 0.6     # how long to stay fast after the button goes down with nothing moving
MOVED_FOR = 0.4


def screens() -> list[Rect]:
    """Every screen, without the menu bar, Dock or taskbar. A menu bar that hides leaves its strip free."""
    areas = [s.availableGeometry() for s in QGuiApplication.screens()]
    if system.menu_bar_hides():
        for a, s in zip(areas, QGuiApplication.screens()):
            a.setTop(s.geometry().top())
    return [Rect(a.x(), a.y(), a.width(), a.height()) for a in areas]


class Watcher(QObject):
    def __init__(self, pets: Callable[[], Iterable[Pet]], changed: Callable[[World], None]) -> None:
        super().__init__()
        self.pets, self.changed = pets, changed
        self.screens, self.windows = screens(), system.windows()
        self.world = World(self.screens, self.windows)
        self.looked = self.moved = self.pressed = 0.0
        self.down = False
        self.timer = QTimer(self, singleShot=True, timeout=self.beat)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)

    def start(self) -> None:
        self.beat()

    def stop(self) -> None:
        self.timer.stop()

    def beat(self) -> None:
        now, pets = time.perf_counter(), list(self.pets())
        if not pets:
            return                                # started again when a pet comes out
        riding = any(p.body.host is not None and p.body.host >= 0 for p in pets)
        if riding:
            down = system.button_down()
            if down and not self.down:
                self.pressed = now
            self.down = down
        every = self.pace(now, riding, pets)
        if now - self.looked >= every - 0.002:
            self.looked = now
            self.look(now)
        # On a window, check the mouse button often, to be quick when a drag begins
        self.timer.start(max(1, round(1000 * min(every, 0.05 if riding else TICK))))

    def pace(self, now: float, riding: bool, pets: list[Pet]) -> float:
        if riding and (now - self.moved < MOVED_FOR or (self.down and now - self.pressed < PRESSED_FOR)):
            return FAST
        if any(p.body.state == "air" for p in pets):
            return FALLING
        if riding:
            return RIDING
        return SEEKING if any(p.brain.plan.act == "climb" for p in pets) else NEVER

    def look(self, now: float) -> None:
        found = system.windows()
        if found == self.windows:
            return
        if {w.id: w.box for w in found} != {w.id: w.box for w in self.windows}:
            self.moved = now
        self.windows = found
        self.rebuild()

    def use_screens(self) -> None:
        self.screens = screens()
        self.rebuild()

    def rebuild(self) -> None:
        self.world = World(self.screens, self.windows)
        self.changed(self.world)
