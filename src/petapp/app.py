"""Puts the parts together."""
import sys

from PySide6.QtCore import QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication

from petapp import paths, store
from petapp.engine.pet import Pet
from petapp.engine.world import Rect, World
from petapp.pets.loader import load_pet
from petapp.platform import system
from petapp.ui.pet_window import PetWindow
from petapp.ui.tray import Tray


def world_now() -> World:
    """Every screen, without the menu bar, Dock or taskbar."""
    areas = [s.availableGeometry() for s in QGuiApplication.screens()]
    return World([Rect(a.x(), a.y(), a.width(), a.height()) for a in areas])


class App:
    def __init__(self) -> None:
        self.file = paths.user_data() / "settings.json"
        self.saved = store.load(self.file)
        files = load_pet(paths.resources() / "pets/tabby", "builtin:tabby")
        world = world_now()
        x, y = self.starting_point(world)
        half = files.cell[0] * files.points * 0.3
        self.pet = Pet(files.clips, world, x, y, half, self.saved.get("level", "Calm"))
        self.pet.calm_motion = system.reduce_motion()
        self.window = PetWindow(files, self.pet, self.toggle, lambda _level: self.save())
        self.tray = Tray(files.name, self.toggle, self.quit)
        app = QGuiApplication.instance()
        self.settle = QTimer(singleShot=True, interval=300, timeout=self.use_new_screens)
        for signal in (app.screenAdded, app.screenRemoved, app.primaryScreenChanged):
            signal.connect(self.screens_changed)
        app.screenAdded.connect(self.watch)
        for s in app.screens():
            self.watch(s)
        self.autosave = QTimer(interval=60_000, timeout=self.save)

    def start(self) -> None:
        self.tray.show()
        if self.saved.get("out", True):
            self.window.appear()
        self.tray.show_state(self.window.isVisible())
        self.autosave.start()

    def starting_point(self, world: World) -> tuple[float, float]:
        """Where it was last time, or dropping in from the top of the main screen."""
        try:
            x, y = float(self.saved["x"]), float(self.saved["y"])
            if any(s.holds(x, y) for s in world.screens):
                return x, y - 1
        except (KeyError, TypeError, ValueError):
            pass
        s = world.screens[0]
        return s.x + s.w * 0.7, s.y + 120

    def watch(self, screen) -> None:
        screen.availableGeometryChanged.connect(self.screens_changed)

    def screens_changed(self, *_) -> None:
        self.settle.start()  # several signals arrive together; act once

    def use_new_screens(self) -> None:
        self.pet.set_world(world_now())
        self.window.wake()

    def toggle(self) -> None:
        if self.window.isVisible():
            self.window.vanish()
        else:
            self.pet.body.y -= 60
            self.pet.body.fall()
            self.pet.player.play("fall")
            self.window.appear()
        self.tray.show_state(self.window.isVisible())
        self.save()

    def save(self) -> None:
        b = self.pet.body
        store.save(self.file, {"x": round(b.x, 1), "y": round(b.y, 1), "out": self.window.isVisible(),
                               "level": self.pet.brain.level})

    def quit(self) -> None:
        self.save()
        QApplication.quit()


def main() -> int:
    qt = QApplication(sys.argv[:1])
    qt.setApplicationName(paths.NAME)
    qt.setQuitOnLastWindowClosed(False)
    system.start()
    app = App()
    app.start()
    qt.aboutToQuit.connect(app.save)
    return qt.exec()
