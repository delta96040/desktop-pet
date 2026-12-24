"""Puts the parts together."""
import sys
import time
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QEvent, QTimer
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtWidgets import QApplication

from petapp import paths, store
from petapp.command import send
from petapp.desk import Desk
from petapp.engine.brain import LEVELS
from petapp.engine.pet import Pet
from petapp.engine.quiet import Quiet, Rules, Signals, Verdict
from petapp.engine.world import World
from petapp.pets.library import Library
from petapp.platform import system
from petapp.platform.base import Item
from petapp.ui.add_window import AddWindow
from petapp.ui.box import still
from petapp.ui.focus_window import FocusWindow
from petapp.ui.link import Link
from petapp.ui.pet_window import PetWindow
from petapp.ui.pets_window import PetsWindow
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
        self.library = Library()
        self.library.clear_bench()
        self.quiet = Quiet(Rules.read(self.saved.get("quiet"), system.USUAL_APPS))
        self.verdict, self.ticked = Verdict(), time.perf_counter()
        self.watcher = Watcher(lambda: [] if self.verdict.hidden else [w.pet for w in self.out.values()], self.use_world)
        self.desk = Desk(self.saved.get("focus"), self.saved.get("nudges"), lambda: self.out, self.desk_changed, self.open_focus)
        self.focus_window: FocusWindow | None = None
        self.pets_window: PetsWindow | None = None
        self.add_window: AddWindow | None = None
        self.link = Link(self.heard)
        self.tray = Tray(system.HIDE_KEYS, self)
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

    def start(self) -> None:
        self.tray.show()
        self.link.listen()
        self.look_around()
        system.hide_hotkey(self.hide_or_show)
        first_time = not self.kept
        for pet_id in list(self.library.entries):
            if self.kept.get(pet_id, {}).get("out", first_time and pet_id == FIRST):
                self.bring_out(pet_id)
        self.show_state()
        self.autosave.start()
        self.notice.start()

    # pets coming and going
    def bring_out(self, pet_id: str) -> bool:
        if pet_id in self.out:
            return True
        entry = self.library.entries.get(pet_id)
        if len(self.out) >= self.max_out or entry is None or entry.pet is None:
            return False
        files = entry.pet
        kept, world = self.kept.get(pet_id, {}), self.watcher.world
        x, y = self.starting_point(kept, world)
        level = kept.get("level") if kept.get("level") in LEVELS else "Calm"
        pet = Pet(files.clips, world, x, y, files.half, level,
                  tall=files.tall, reach=files.reach, hang_length=files.hang_length)
        pet.reduce_motion(system.reduce_motion())
        self.out[pet_id] = PetWindow(files, pet, lambda: self.send_home(pet_id), lambda _level: self.save(),
                                     lambda: self.focus_items(pet_id))
        pet.set_mood(self.desk.mood(pet_id, self.verdict.mood, time.time()))
        if not self.verdict.hidden:
            self.out[pet_id].appear()
            self.watcher.start()
        return True

    def send_home(self, pet_id: str) -> None:
        window = self.out.pop(pet_id, None)
        if window:
            if self.desk.holder is window:
                self.desk.hide()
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
        self.tray.show_state(bool(self.out), self.verdict.hidden, self.quiet.rules.on)
        self.tray.show_focus(self.desk.focus)
        if self.pets_window:
            self.pets_window.show_out()

    # the shelf
    def picture(self, pet_id: str, pose: str = "idle") -> QImage:
        return still(self.library.entries[pet_id].folder / "big.webp", pose)

    def bring_forward(self, window) -> None:
        window.show()
        window.raise_()
        window.activateWindow()
        system.come_forward()

    def open_pets(self) -> None:
        if self.pets_window is None:
            self.pets_window = PetsWindow(self, self.open_add)
        self.pets_window.show_out()
        self.bring_forward(self.pets_window)

    def open_add(self, path: Path | None = None) -> None:
        if self.add_window is None:
            self.add_window = AddWindow(self.library, self.pet_added)
        self.bring_forward(self.add_window)
        if path:
            self.add_window.open(path)

    def pet_added(self, pet_id: str) -> None:
        self.pets_changed()
        self.open_pets()
        self.pets_window.show_new(pet_id)

    def pets_changed(self) -> None:
        if self.pets_window:
            self.pets_window.reload()

    def forget(self, pet_id: str) -> None:
        """A pet was thrown away."""
        self.kept.pop(pet_id, None)
        self.pets_changed()
        self.save()

    def heard(self, message: dict) -> None:
        """From the `pet` command, or from opening the app or a pet file again."""
        if message.get("do") == "hello":
            self.open_pets()
        elif message.get("do") == "open" and isinstance(message.get("path"), str):
            self.open_add(Path(message["path"]))
        else:
            self.desk.heard(message)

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
        now, tick = time.time(), time.perf_counter()
        if self.verdict.hidden == "full screen" and self.desk.breaks_through:
            self.verdict = replace(self.verdict, hidden="")
        if bool(before.hidden) != bool(self.verdict.hidden):
            self.show_or_hide()
        if before.hidden != self.verdict.hidden:
            self.show_state()
        self.desk.tick(min(5.0, tick - self.ticked), seen, self.verdict, now)
        self.ticked = tick
        for pet_id, window in self.out.items():
            mood = self.desk.mood(pet_id, self.verdict.mood, now)
            if mood != window.pet.mood or self.verdict.greet:
                window.pet.set_mood(mood)
                if self.verdict.greet:
                    window.pet.cheer(2.8)
                window.wake()
        if self.focus_window and self.focus_window.isVisible():
            self.focus_window.refresh()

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

    # focus and reminders
    def desk_changed(self) -> None:
        self.show_state()
        if self.focus_window:
            self.focus_window.refresh()
        self.save()

    def focus_items(self, pet_id: str = "") -> list[Item]:
        if self.desk.focus.running:
            return [Item("Stop focus", self.stop_focus)]
        minutes = self.desk.focus.minutes
        return [Item(f"Start {minutes} min focus", lambda: self.start_focus(minutes, pet_id))]

    def start_focus(self, minutes: int, pet_id: str = "") -> None:
        self.desk.start_focus(minutes, pet_id)
        self.look_around()

    def stop_focus(self) -> None:
        self.desk.stop_focus()
        self.look_around()

    def open_focus(self) -> None:
        if self.focus_window is None:
            self.focus_window = FocusWindow(self.desk.focus, self.portrait, self.start_focus, self.stop_focus)
        self.focus_window.refresh()
        self.bring_forward(self.focus_window)

    def portrait(self) -> tuple[Path, str]:
        """The pet in the Focus window: its large pictures and its name."""
        entries = self.library.entries
        entry = entries.get(self.desk.focus.pet) or entries.get(next(iter(self.out), FIRST)) or entries[FIRST]
        return entry.folder / "big.webp", entry.name

    def switch_nudge(self, kind: str, on: bool) -> None:
        self.desk.nudges.switch(kind, on)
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
                               "quiet": self.quiet.rules.as_dict(),
                               "focus": self.desk.focus.as_dict(), "nudges": self.desk.nudges.as_dict()})

    def quit(self) -> None:
        self.save()
        self.link.close()
        QApplication.quit()


class PetApplication(QApplication):
    """On a Mac, double-clicking a pet file arrives as an event, sometimes before the app is ready."""
    app: App | None = None
    waiting: Path | None = None

    def event(self, e) -> bool:
        if e.type() == QEvent.Type.FileOpen and e.file():
            if self.app:
                self.app.open_add(Path(e.file()))
            else:
                self.waiting = Path(e.file())
            return True
        return super().event(e)


def main() -> int:
    qt = PetApplication(sys.argv[:1])
    qt.setApplicationName(paths.NAME)
    qt.setQuitOnLastWindowClosed(False)
    system.start()
    file = next((Path(a).absolute() for a in sys.argv[1:] if Path(a).suffix.lower() == ".petpack" and Path(a).exists()), None)
    if send({"do": "open", "path": str(file)} if file else {"do": "hello"}):      # already open, so one is enough
        return 0
    app = App()
    app.start()
    qt.app = app
    if file := file or qt.waiting:
        app.open_add(file)
    qt.aboutToQuit.connect(app.save)
    return qt.exec()
