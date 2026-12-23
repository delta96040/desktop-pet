"""Puts the parts together."""
import sys
import time

from PySide6.QtCore import QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication

from petapp import paths, store
from petapp.engine.brain import LEVELS
from petapp.engine.pet import Pet
from petapp.engine.quiet import Quiet, Rules, Signals, Verdict
from petapp.engine.world import World
from petapp.pets.loader import load_pet
from petapp.platform import system
from petapp.ui.pet_window import PetWindow
from petapp.ui.tray import Tray
from petapp.ui.watcher import Watcher

FIRST = "tabby"
MAX_OUT = 3
NOTICE = 500        # milliseconds between looks at what the person is doing


class App:
    def __init__(self) -> None:
        self.file = paths.user_data() / "settings.json"
        self.saved = store.load(self.file)
        self.kept: dict[str, dict] = {k: v for k, v in self._section("pets").items() if isinstance(v, dict)}
        limit = self.saved.get("max_out")
        self.max_out = limit if isinstance(limit, int) and limit > 0 else MAX_OUT
        self.out: dict[str, PetWindow] = {}
        self.quiet = Quiet(Rules.read(self.saved.get("quiet"), system.USUAL_APPS))
        self.verdict = Verdict()
        self.watcher = Watcher(lambda: [] if self.verdict.hidden else [w.pet for w in self.out.values()], self.use_world)
        self.tray = Tray(self.pet_names(), system.HIDE_KEYS, self.toggle, self.hide_or_show, self.switch_quiet, self.quit)
        app = QGuiApplication.instance()
        self.settle = QTimer(singleShot=True, interval=300, timeout=self.watcher.use_screens)
        for signal in (app.screenAdded, app.screenRemoved, app.primaryScreenChanged):
            signal.connect(self.screens_changed)
        app.screenAdded.connect(self.watch)
        for s in app.screens():
            self.watch(s)
        self.autosave = QTimer(interval=60_000, timeout=self.save)
        self.notice = QTimer(interval=NOTICE, timeout=self.look_around)

    def _section(self, name: str) -> dict:
        found = self.saved.get(name)
        return found if isinstance(found, dict) else {}

    def pet_names(self) -> dict[str, str]:
        """Pet folders and the names people see."""
        folders = sorted(p.parent for p in (paths.resources() / "pets").glob("*/pet.json"))
        return {f.name: load_pet(f, f.name).name for f in folders}

    def start(self) -> None:
        self.tray.show()
        self.look_around()
        system.hide_hotkey(self.hide_or_show)
        first_time = not self.kept
        for pet_id in self.tray.names:
            if self.kept.get(pet_id, {}).get("out", first_time and pet_id == FIRST):
                self.bring_out(pet_id)
        self.show_state()
        self.autosave.start()
        self.notice.start()

    # pets coming and going
    def bring_out(self, pet_id: str) -> bool:
        if pet_id in self.out:
            return True
        if len(self.out) >= self.max_out:
            return False
        files = load_pet(paths.resources() / "pets" / pet_id, f"builtin:{pet_id}")
        kept, world = self.kept.get(pet_id, {}), self.watcher.world
        x, y = self.starting_point(kept, world)
        level = kept.get("level") if kept.get("level") in LEVELS else "Calm"
        pet = Pet(files.clips, world, x, y, files.half, level,
                  tall=files.tall, reach=files.reach, hang_length=files.hang_length)
        pet.reduce_motion(system.reduce_motion())
        self.out[pet_id] = PetWindow(files, pet, lambda: self.send_home(pet_id), lambda _level: self.save())
        pet.set_mood(self.verdict.mood)
        if not self.verdict.hidden:
            self.out[pet_id].appear()
            self.watcher.start()
        return True

    def send_home(self, pet_id: str) -> None:
        window = self.out.pop(pet_id, None)
        if window:
            self.kept[pet_id] = {**self.place_of(window), "out": False}
            window.vanish()
            window.deleteLater()                  # its pictures are large, so let them go
        self.show_state()
        self.save()

    def toggle(self, pet_id: str) -> None:
        if pet_id in self.out:
            self.send_home(pet_id)
        else:
            self.quiet.asked = False              # asking for a pet means wanting to see it
            self.look_around()
            self.bring_out(pet_id)
            self.show_state()
            self.save()

    def show_state(self) -> None:
        self.tray.show_state(set(self.out), len(self.out) >= self.max_out, self.verdict.hidden, self.quiet.rules.on)

    def starting_point(self, kept: dict, world: World) -> tuple[float, float]:
        """A little above where it was last time, or dropping in from the top of the main screen."""
        try:
            x, y = float(kept["x"]), float(kept["y"])
            if any(s.holds(x, y) for s in world.screens):
                return x, y - 60
        except (KeyError, TypeError, ValueError):
            pass
        s = world.screens[0]
        return s.x + s.w * (0.7 - 0.12 * len(self.out)), s.y + 120

    # staying quiet
    def look_around(self) -> None:
        rules = self.quiet.rules
        seen = Signals(system.keys_pressed(), system.idle_seconds(), rules.on and rules.full_screen and system.full_screen(),
                       system.front_app() if rules.on and rules.apps else "")
        before, self.verdict = self.verdict, self.quiet.judge(seen, time.perf_counter())
        if bool(before.hidden) != bool(self.verdict.hidden):
            self.show_or_hide()
        if before.hidden != self.verdict.hidden:
            self.show_state()
        for window in self.out.values():
            if self.verdict.mood != window.pet.mood or self.verdict.greet:
                window.pet.set_mood(self.verdict.mood)
                if self.verdict.greet:
                    window.pet.cheer(2.8)
                window.wake()

    def show_or_hide(self) -> None:
        if self.verdict.hidden:
            for window in self.out.values():
                window.vanish()
            return
        self.watcher.look(time.perf_counter())    # the windows have probably moved meanwhile
        for window in self.out.values():
            window.appear()
        self.watcher.start()

    def hide_or_show(self) -> None:
        """The hotkey, and the line in the menu."""
        if self.verdict.hidden in ("full screen", "app"):
            return                                # already hidden, and it comes back by itself
        self.quiet.asked = not self.quiet.asked
        self.look_around()

    def switch_quiet(self, on: bool) -> None:
        self.quiet.rules.on = on
        self.look_around()
        self.show_state()
        self.save()

    # the desktop changing
    def use_world(self, world: World) -> None:
        for window in self.out.values():
            window.pet.set_world(world)
            window.wake()

    def watch(self, screen) -> None:
        screen.availableGeometryChanged.connect(self.screens_changed)

    def screens_changed(self, *_) -> None:
        self.settle.start()  # several signals arrive together; act once

    # saving
    @staticmethod
    def place_of(window: PetWindow) -> dict:
        b = window.pet.body
        return {"x": round(b.x, 1), "y": round(b.y, 1), "out": True, "level": window.pet.brain.level}

    def save(self) -> None:
        self.kept.update({pet_id: self.place_of(w) for pet_id, w in self.out.items()})
        store.save(self.file, {**self.saved, "pets": self.kept, "max_out": self.max_out,
                               "quiet": self.quiet.rules.as_dict()})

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
