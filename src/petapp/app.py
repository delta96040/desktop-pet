"""Puts the parts together."""
import random
import sys
import time
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QEvent, QTimer
from PySide6.QtGui import QGuiApplication, QIcon, QImage, QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication

from petapp import paths, store
from petapp.command import send
from petapp.desk import Desk
from petapp.engine.brain import LEVELS
from petapp.engine.nature import Nature, lean
from petapp.engine.pet import Pet
from petapp.engine.quiet import Quiet, Rules, Signals, Verdict
from petapp.engine.world import World
from petapp.pets import natures
from petapp.pets.library import Library
from petapp.pets.loader import PetFiles
from petapp.platform import system
from petapp.platform.base import Item, Keys
from petapp.stream import Stream
from petapp.ui.add_window import AddWindow
from petapp.ui.alarms_window import AlarmsWindow
from petapp.ui.box import still
from petapp.ui.community_window import CommunityWindow
from petapp.ui.focus_window import FocusWindow
from petapp.ui.more_window import MoreWindow
from petapp.ui.link import Link
from petapp.ui.nature_window import NatureWindow
from petapp.ui.pet_window import PetWindow
from petapp.ui.pets_window import PetsWindow
from petapp.ui.settings_window import SettingsWindow
from petapp.ui.stream_window import StreamWindow
from petapp.ui.tray import Tray
from petapp.ui.watcher import Watcher
from petapp.ui.welcome_window import WelcomeWindow

FIRST = "tabby"
MAX_OUT = 3
MOST = 20           # pets on the desktop, counting copies
CROWD = 8           # they stop copying themselves here
TAPS = 50           # milliseconds between looks at the key count, only while pets jump to it
JUMPS = ("off", "one", "all")
SIZES = (0.35, 2.5)  # the smallest and largest a pet can be, whatever its own size and the size of every pet say
NOTICE = 500        # milliseconds between looks at what the person is doing


def kind(pet_id: str) -> str:
    """Which pet this is. A copy is called "shiba#2", and is the same pet with the same settings."""
    return pet_id.partition("#")[0]


class App:
    def __init__(self) -> None:
        self.file = paths.user_data() / "settings.json"
        self.saved = store.load(self.file)
        self.kept: dict[str, dict] = {k: v for k, v in self._section("pets").items() if isinstance(v, dict)}
        limit = self.saved.get("max_out")
        self.max_out = limit if isinstance(limit, int) and limit > 0 else MAX_OUT
        size = self.saved.get("size")
        self.size = max(0, min(100, size)) if type(size) is int else 50      # of every pet: 0 is half, 100 is double
        self.jumps = self.saved.get("jumps") if self.saved.get("jumps") in JUMPS else "off"
        self.multiply = self.saved.get("multiply") is True       # pets copy themselves now and then
        self.next_copy = random.uniform(60, 180)
        self.out: dict[str, PetWindow] = {}
        self.library = Library(self.saved.get("look") if self.saved.get("look") in ("drawn", "toy") else "drawn")
        self.library.clear_bench()
        self.quiet = Quiet(Rules.read(self.saved.get("quiet"), system.USUAL_APPS))
        self.verdict, self.ticked = Verdict(), time.perf_counter()
        self.watcher = Watcher(lambda: [] if self.verdict.hidden else [w.pet for w in self.everyone], self.use_world)
        self.desk = Desk(self.saved.get("focus"), self.saved.get("nudges"), lambda: self.out, self.desk_changed, self.open_focus,
                         self.remarks, self.saved.get("alarms"), lambda: system.play(paths.resources() / "sounds" / "cheer.wav"))
        self.called = ""                          # a pet that came out only to ring an alarm
        self.focus_window: FocusWindow | None = None
        self.pets_window: PetsWindow | None = None
        self.add_window: AddWindow | None = None
        self.settings_window: SettingsWindow | None = None
        self.nature_window: NatureWindow | None = None
        self.welcome_window: WelcomeWindow | None = None
        self.community_window: CommunityWindow | None = None
        self.more_window: MoreWindow | None = None
        self.alarms_window: AlarmsWindow | None = None
        self.stream_window: StreamWindow | None = None
        self.stream = Stream(self, self._section("stream"))
        self.keys = Keys.read(self.saved.get("hotkey")) or system.HIDE_KEYS
        self.swapping = ""                        # the pet to replace with the next one picked from the shelf
        self.link = Link(self.heard)
        self.tray = Tray(self)
        app = QGuiApplication.instance()
        self.settle = QTimer(singleShot=True, interval=300, timeout=self.watcher.use_screens)
        for signal in (app.screenAdded, app.screenRemoved, app.primaryScreenChanged):
            signal.connect(self.screens_changed)
        app.screenAdded.connect(self.watch)
        for s in app.screens():
            self.watch(s)
        self.autosave = QTimer(interval=60_000, timeout=self.save)
        self.notice = QTimer(interval=NOTICE, timeout=self.look_around)
        self.taps = QTimer(interval=TAPS, timeout=self.jump_to_keys)
        self.tapped, self.turn = 0, 0
        self.set_jumps(self.jumps, save=False)

    def _section(self, name: str) -> dict:
        found = self.saved.get(name)
        return found if isinstance(found, dict) else {}

    def start(self) -> None:
        self.tray.show()
        self.link.listen()
        self.look_around()
        system.hide_hotkey(self.hide_or_show, self.keys)
        for pet_id in [*self.library.entries, *(i for i in self.kept if "#" in i)]:
            if self.kept.get(pet_id, {}).get("out"):
                self.bring_out(pet_id)
        if not self.kept:
            self.open_welcome()
        elif not self.out:                        # opening the app must always show something
            self.open_pets()
        self.show_state()
        self.autosave.start()
        self.notice.start()

    # pets coming and going
    def bring_out(self, pet_id: str) -> bool:
        if pet_id in self.out:
            return True
        entry = self.library.entries.get(kind(pet_id))
        full = len(self.out) >= MOST if "#" in pet_id else self.full
        if full or entry is None or entry.pet is None:
            return False
        nature = self.nature_of(pet_id)
        files = self.files_of(pet_id)
        kept, world = self.kept.get(pet_id, {}), self.watcher.world
        x, y = self.starting_point(kept, world)
        level = kept.get("level") if kept.get("level") in LEVELS else "Calm"
        pet = Pet(files.clips, world, x, y, files.half, level,
                  tall=files.tall, reach=files.reach, hang_length=files.hang_length, nature=nature)
        pet.reduce_motion(system.reduce_motion())
        self.out[pet_id] = PetWindow(files, pet, lambda: self.send_home(pet_id), lambda _level: self.save(),
                                     lambda: self.focus_items(pet_id), lambda: self.own_items(pet_id))
        self.out[pet_id].sounds = self.kept.get(kind(pet_id), {}).get("sounds") is True
        pet.set_mood(self.desk.mood(pet_id, self.verdict.mood, time.time()))
        if not self.verdict.hidden:
            self.out[pet_id].appear()
            self.watcher.start()
        return True

    @property
    def everyone(self) -> list[PetWindow]:
        """Your pets, and the ones of viewers in Twitch mode."""
        return [*self.out.values(), *self.stream.pets.values()]

    @property
    def full(self) -> bool:
        """As many different pets are out as you allow. Copies don't count."""
        return len({kind(i) for i in self.out}) >= self.max_out or len(self.out) >= MOST

    def same(self, pet_id: str) -> list[str]:
        """This pet and its copies, as far as they're out."""
        return [i for i in self.out if kind(i) == kind(pet_id)]

    def duplicate(self, pet_id: str) -> str:
        """Another one just like it hops out beside it. Returns its id, or "" if the desktop is full."""
        if pet_id not in self.out or len(self.out) >= MOST:
            return ""
        first = self.out[pet_id].pet
        new = next(i for n in range(2, MOST + 2) if (i := f"{kind(pet_id)}#{n}") not in self.out)
        self.kept[new] = {"level": first.brain.level, "x": first.body.x, "y": first.body.y}
        if not self.bring_out(new):
            self.kept.pop(new)
            return ""
        window, way = self.out[new], random.choice((-1, 1))
        body = window.pet.body
        body.x, body.y = first.body.x, first.body.y
        if first.calm_motion:
            body.x += way * first.body.half * 2
        else:
            body.fall(way * random.uniform(120, 220), -460)
        window.wake()
        self.show_state()
        self.save()
        return new

    def keep_only(self, pet_id: str) -> None:
        for i in self.same(pet_id):
            if i != pet_id:
                self.send_home(i)

    def send_home(self, pet_id: str) -> None:
        window = self.out.pop(pet_id, None)
        if window:
            if self.desk.holder is window:
                self.desk.hide()
            if "#" in pet_id:
                self.kept.pop(pet_id, None)
            else:
                self.kept[pet_id] = {**self.kept.get(pet_id, {}), **self.place_of(window), "out": False}
            window.vanish()
            window.deleteLater()                  # its pictures are large, so let them go
        self.show_state()
        self.save()

    def toggle(self, pet_id: str) -> None:
        if here := self.same(pet_id):
            for i in here:
                self.send_home(i)
        else:
            if self.swapping in self.out:         # it takes the other one's place
                place = self.place_of(self.out[self.swapping])
                self.send_home(self.swapping)
                self.kept[pet_id] = {**self.kept.get(pet_id, {}), "x": place["x"], "y": place["y"]}
            self.swapping = ""
            self.quiet.asked = False              # asking for a pet means wanting to see it
            self.look_around()
            if self.bring_out(pet_id):
                self.out[pet_id].pet.brain.show_off()
            self.show_state()
            self.save()

    def show_state(self) -> None:
        self.tray.show_state(bool(self.everyone), self.verdict.hidden, self.quiet.rules.on)
        self.tray.show_focus(self.desk.focus)
        if self.pets_window:
            self.pets_window.show_out()

    # what a pet is like
    def base_nature(self, pet_id: str) -> Nature:
        e = self.library.entries[kind(pet_id)]
        return natures.nature(e.pet.number if e.pet and not e.own else 0)

    def nature_of(self, pet_id: str) -> Nature:
        return self.base_nature(pet_id).changed(self.kept.get(kind(pet_id), {}).get("nature"))

    def lines_of(self, pet_id: str) -> tuple[str, ...]:
        e = self.library.entries[pet_id]
        return natures.tidy_lines(self.kept.get(pet_id, {}).get("lines"), e.pet.number if e.pet and not e.own else 0)

    def remarks(self) -> dict[str, tuple[float, tuple[str, ...]]]:
        """Copies keep quiet, so a crowd isn't louder than one."""
        first = {kind(i): i for i in reversed(self.out)}
        return {i: (self.out[i].pet.brain.nature.silence, self.lines_of(k)) for k, i in first.items()}

    def keep(self, pet_id: str, what: str, value: object) -> None:
        """Remember one of the user's choices about a pet. None goes back to the original."""
        mine = {k: v for k, v in self.kept.get(pet_id, {"out": False}).items() if k != what}
        self.kept[pet_id] = mine if value is None else {**mine, what: value}

    def set_nature(self, pet_id: str, nature: Nature) -> None:
        before = self.nature_of(pet_id)
        self.keep(pet_id, "nature", None if nature == self.base_nature(pet_id) else nature.as_dict())
        for i in self.same(pet_id):
            window = self.out[i]
            window.pet.set_nature(nature)
            if nature.size != before.size:
                window.reshape(self.files_of(pet_id))
            window.wake()

    def set_lines(self, pet_id: str, lines: list[str] | None) -> None:
        self.keep(pet_id, "lines", lines)
        self.save()

    def set_sounds(self, pet_id: str, on: bool) -> None:
        self.keep(pet_id, "sounds", on or None)
        for i in self.same(pet_id):
            self.out[i].sounds = on
            self.out[i].sound("cheer")
        self.save()

    def own_items(self, pet_id: str) -> list[Item]:
        copies = len(self.same(pet_id)) > 1
        return [*[Item("Duplicate", lambda: self.duplicate(pet_id))] * (len(self.out) < MOST),
                *[Item("Keep only this one", lambda: self.keep_only(pet_id))] * copies,
                Item("Change pet", lambda: self.change(pet_id)),
                Item(f"{self.library.entries[kind(pet_id)].name}'s settings", lambda: self.open_nature(kind(pet_id)))]

    def change(self, pet_id: str) -> None:
        self.swapping = pet_id
        self.open_pets()
        self.pets_window.show_all()
        self.pets_window.say(f"Pick the pet that takes {self.library.entries[kind(pet_id)].name}'s place.")

    # the shelf
    def picture(self, pet_id: str, pose: str = "idle") -> QImage:
        return still(self.library.entries[pet_id].folder / "big.webp", pose)

    def bring_forward(self, window) -> None:
        if not window.property("keys"):           # the same shortcuts in every window
            window.setProperty("keys", True)
            QShortcut(QKeySequence("Ctrl+,"), window, self.open_settings)
            QShortcut(QKeySequence("Ctrl+Q"), window, self.quit)
        window.show()
        window.raise_()
        window.activateWindow()
        system.come_forward()

    def open_pets(self) -> None:
        if self.pets_window is None:
            self.pets_window = PetsWindow(self, self.open_add)
        self.pets_window.show_out()
        self.bring_forward(self.pets_window)

    def open_nature(self, pet_id: str) -> None:
        if self.nature_window is None:
            self.nature_window = NatureWindow(self)
        self.nature_window.show_pet(pet_id)
        self.bring_forward(self.nature_window)

    def open_settings(self) -> None:
        if self.settings_window is None:
            self.settings_window = SettingsWindow(self)
        self.settings_window.refresh()
        self.bring_forward(self.settings_window)

    def open_welcome(self) -> None:
        if self.welcome_window is None:
            self.welcome_window = WelcomeWindow(self)
        self.bring_forward(self.welcome_window)

    def open_community(self) -> None:
        if self.community_window is None:
            self.community_window = CommunityWindow(self)
        self.bring_forward(self.community_window)
        self.community_window.load()

    def open_alarms(self) -> None:
        if self.alarms_window is None:
            self.alarms_window = AlarmsWindow(self)
        self.alarms_window.refresh()
        self.bring_forward(self.alarms_window)

    def open_stream(self) -> None:
        if self.stream_window is None:
            self.stream_window = StreamWindow(self)
        self.stream_window.refresh()
        self.bring_forward(self.stream_window)

    def open_more(self) -> None:
        if self.more_window is None:
            self.more_window = MoreWindow()
        self.bring_forward(self.more_window)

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
        for i in [i for i in self.kept if kind(i) == pet_id]:
            self.kept.pop(i)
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
        return s.x + s.w * (0.7 - 0.12 * (len(self.out) % 6)), s.y + 120

    # staying quiet
    def look_around(self) -> None:
        rules = self.quiet.rules
        seen = Signals(system.keys_pressed(), system.idle_seconds(), rules.on and rules.full_screen and system.full_screen(),
                       system.front_app() if rules.on and rules.apps else "")
        before, self.verdict = self.verdict, self.quiet.judge(seen, time.perf_counter())
        now, tick = time.time(), time.perf_counter()
        if self.verdict.hidden == "full screen" and self.desk.breaks_through:
            self.verdict = replace(self.verdict, hidden="")
        ringing = self.desk.ringing
        if ringing:
            self.verdict = replace(self.verdict, hidden="")
        if bool(before.hidden) != bool(self.verdict.hidden):
            self.show_or_hide()
        if before.hidden != self.verdict.hidden:
            self.show_state()
        self.answer_alarm(ringing)
        self.desk.tick(min(5.0, tick - self.ticked), seen, self.verdict, now)
        self.copy_themselves(min(5.0, tick - self.ticked))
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

    def answer_alarm(self, ringing: bool) -> None:
        """With every pet in its box, one comes out for the alarm and goes back afterwards."""
        if ringing and not self.out:
            home = [i for i in self.kept if i in self.library.entries and self.library.entries[i].pet]
            self.called = home[0] if home else FIRST
            self.bring_out(self.called)
            self.show_state()
        elif self.called and not ringing:
            called, self.called = self.called, ""
            self.send_home(called)

    def copy_themselves(self, dt: float) -> None:
        """If you allow it, a pet makes another one of itself every few minutes, up to a small crowd."""
        if not self.multiply or self.verdict.hidden or self.verdict.mood or self.desk.focus.running or len(self.out) >= CROWD:
            return
        self.next_copy -= dt
        able = [i for i, w in self.out.items() if w.pet.body.state == "ground"]
        if self.next_copy <= 0 and able:
            self.next_copy = random.uniform(60, 180)
            self.duplicate(random.choice(able))

    def set_multiply(self, on: bool) -> None:
        self.multiply = on
        self.save()

    def set_jumps(self, how: str, save: bool = True) -> None:
        self.jumps, self.tapped = how, system.keys_pressed()
        self.taps.start() if how != "off" else self.taps.stop()
        if save:
            self.save()

    def jump_to_keys(self) -> None:
        """Only how many keys were pressed is known, never which."""
        keys = system.keys_pressed()
        if keys == self.tapped or self.verdict.hidden:
            self.tapped = keys
            return
        self.tapped, pets = keys, list(self.out.values())
        if self.jumps == "one" and pets:
            self.turn += 1
            pets = [pets[self.turn % len(pets)]]
        for w in pets:
            w.pet.jump()
            w.wake()

    def show_or_hide(self) -> None:
        if self.verdict.hidden:
            for window in self.everyone:
                window.vanish()
            return
        self.watcher.look(time.perf_counter())    # the windows have probably moved meanwhile
        for window in self.everyone:
            window.appear()
        self.watcher.start()

    def hide_or_show(self) -> None:
        """The hotkey, and the line in the menu."""
        if self.verdict.hidden in ("full screen", "app"):
            return                                # already hidden, and it comes back by itself
        self.quiet.asked = not self.quiet.asked
        self.look_around()

    def set_keys(self, keys: Keys) -> bool:
        """Another shortcut for hiding. False if the system won't give it to us, and then the old one stays."""
        if not system.hide_hotkey(self.hide_or_show, keys):
            system.hide_hotkey(self.hide_or_show, self.keys)
            return False
        self.keys = keys
        self.show_state()
        self.save()
        return True

    def set_max_out(self, most: int) -> None:
        self.max_out = most
        self.save()

    def files_of(self, pet_id: str) -> PetFiles:
        """A pet at the size it should be: its own size, and the size of every pet."""
        by = self.nature_of(pet_id).scale * lean(self.size, 2.0)
        return self.library.entries[kind(pet_id)].pet.scaled(max(SIZES[0], min(SIZES[1], by)))

    def set_size(self, size: int) -> None:
        """Every pet at once. The window that asks for it saves when it's done moving."""
        self.size = size
        for pet_id, window in self.out.items():
            window.reshape(self.files_of(pet_id))
        for window in self.stream.pets.values():
            window.reshape(self.files_of(window.kind))

    def set_look(self, style: str) -> None:
        """Our own pets, drawn or as toys. They change where they are, and pets the user added stay the same."""
        if style == self.library.style:
            return
        self.library.style = style
        self.library.refresh()
        for pet_id, window in self.out.items():
            entry = self.library.entries.get(kind(pet_id))
            if entry and entry.pet and not entry.own:
                window.dress(self.files_of(pet_id))
        for window in self.stream.pets.values():
            window.dress(self.files_of(window.kind))
        self.pets_changed()
        for w in (self.settings_window, self.focus_window, self.welcome_window):
            if w:
                w.refresh()
        if self.nature_window and self.nature_window.pet_id in self.library.entries:
            self.nature_window.show_pet(self.nature_window.pet_id)
        self.save()

    def switch_quiet(self, on: bool) -> None:
        self.quiet.rules.on = on
        self.rules_changed()

    def show_over_full_screen(self) -> None:
        self.quiet.rules.full_screen = False
        self.rules_changed()

    def rules_changed(self) -> None:
        self.look_around()
        self.show_state()
        self.save()
        if self.settings_window:
            self.settings_window.refresh()

    # focus and reminders
    def desk_changed(self) -> None:
        self.show_state()
        if self.focus_window:
            self.focus_window.refresh()
        if self.alarms_window:
            self.alarms_window.refresh()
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
        entry = entries.get(kind(self.desk.focus.pet)) or entries.get(kind(next(iter(self.out), FIRST))) or entries[FIRST]
        return entry.folder / "big.webp", entry.name

    def switch_nudge(self, kind: str, on: bool) -> None:
        self.desk.nudges.switch(kind, on)
        self.save()
        if self.settings_window:
            self.settings_window.refresh()

    def set_every(self, kind: str, minutes: int) -> None:
        self.desk.nudges.set_every(kind, minutes)
        self.save()

    # the desktop changing
    def use_world(self, world: World) -> None:
        for window in self.everyone:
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
        self.kept.update({pet_id: {**self.kept.get(pet_id, {}), **self.place_of(w)} for pet_id, w in self.out.items()})
        store.save(self.file, {**self.saved, "pets": self.kept, "max_out": self.max_out, "look": self.library.style, "size": self.size,
                               "jumps": self.jumps, "multiply": self.multiply, "hotkey": self.keys.as_dict(),
                               "quiet": self.quiet.rules.as_dict(),
                               "focus": self.desk.focus.as_dict(), "nudges": self.desk.nudges.as_dict(),
                               "alarms": self.desk.alarms.as_dict(), "stream": self.stream.as_dict()})

    def quit(self) -> None:
        self.save()
        self.stream.stop()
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
    qt.setWindowIcon(QIcon(str(paths.resources() / "icon.png")))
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
