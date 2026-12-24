"""Twitch mode: everyone who chats gets a pet with their name on it, until they've been quiet for a while."""
import random
import time
from typing import TYPE_CHECKING

from PySide6.QtCore import QTimer

from petapp.engine.pet import Pet
from petapp.features.stream import ORDERS, Guests, Line, channel_of, pick
from petapp.platform import system
from petapp.platform.base import Item
from petapp.ui.chat import OFF, ON, Chat
from petapp.ui.pet_window import PetWindow

if TYPE_CHECKING:
    from petapp.app import App


class Stream:
    def __init__(self, app: "App", saved: dict) -> None:
        self.app = app
        self.channel = channel_of(str(saved.get("channel", "")))
        self.names = saved.get("names") is not False
        self.guests = Guests.saved(saved)
        self.pets: dict[str, PetWindow] = {}
        self.chat = Chat(self.heard, self.changed)
        self.clock = QTimer(interval=1000, timeout=self.tidy)

    def as_dict(self) -> dict:
        return {"channel": self.channel, "names": self.names, "most": self.guests.most, "quiet": self.guests.quiet}

    @property
    def running(self) -> bool:
        return self.chat.state != OFF

    # connecting
    def start(self, channel: str) -> bool:
        name = channel_of(channel)
        if not name:
            return False
        self.stop()
        self.channel = name
        self.chat.start(name)
        self.clock.start()
        self.app.save()
        return True

    def stop(self) -> None:
        self.clock.stop()
        self.chat.stop()
        self.guests.heard.clear()
        self.guests.barred.clear()
        for who in list(self.pets):
            self.leave(who)

    def changed(self) -> None:
        if self.app.stream_window:
            self.app.stream_window.refresh()

    # viewers
    def heard(self, line: Line) -> None:
        fine, room = self.guests.welcome(line.who, time.monotonic())
        if room:
            self.leave(room)
        if not fine:
            return
        word, _, rest = line.text.strip().partition(" ")
        word = word.lower()
        if word == "!pet" and (wanted := self.called(rest)):
            self.leave(line.who)
            self.come(line.who, line.name, wanted)
        elif line.who not in self.pets:
            self.come(line.who, line.name, pick(line.who, self.choice()))
        if window := self.pets.get(line.who):
            if word in ORDERS and not window.pet.calm_motion:
                window.pet.ask(ORDERS[word])
            else:
                window.pet.jump()
            window.wake()

    def choice(self) -> list[str]:
        """Our own pets and yours, but never the ones you added for home use only: a stream is public."""
        return [e.id for e in self.app.library.entries.values() if e.pet and not (e.own and e.pet.owner == "other")]

    def called(self, name: str) -> str:
        name = name.strip().casefold()
        return next((i for i in self.choice() if name in (i, self.app.library.entries[i].name.casefold())), "") if name else ""

    def come(self, who: str, name: str, pet_id: str) -> None:
        app, files = self.app, self.app.files_of(pet_id)
        world = app.watcher.world
        s = world.screens[0]
        pet = Pet(files.clips, world, s.x + s.w * random.uniform(0.08, 0.92), s.y + 120, files.half, "Calm", tall=files.tall,
                  reach=files.reach, hang_length=files.hang_length, nature=app.nature_of(pet_id))
        pet.reduce_motion(system.reduce_motion())
        window = PetWindow(files, pet, lambda: self.send_home(who), lambda _level: None, lambda: [Item(name)],
                           lambda: [Item(f"Keep {name} away", lambda: self.bar(who))])
        window.kind, window.name = pet_id, name
        window.label = name if self.names else ""
        window.setAccessibleName(name)
        self.pets[who] = window
        if not app.verdict.hidden:
            window.appear()
            app.watcher.start()
        app.show_state()
        self.changed()

    def leave(self, who: str) -> None:
        if window := self.pets.pop(who, None):
            window.vanish()
            window.deleteLater()
            self.app.show_state()
            self.changed()

    def send_home(self, who: str) -> None:
        """They get a pet again the next time they write."""
        self.guests.heard.pop(who, None)
        self.leave(who)

    def bar(self, who: str) -> None:
        self.guests.barred.add(who)
        self.send_home(who)

    def tidy(self) -> None:
        for who in self.guests.gone(time.monotonic()):
            self.leave(who)

    # your choices
    def choose(self, most: int | None = None, quiet: int | None = None, names: bool | None = None) -> None:
        self.guests.most, self.guests.quiet = most or self.guests.most, quiet or self.guests.quiet
        if names is not None:
            self.names = names
            for w in self.pets.values():
                w.label = w.name if names else ""
                w.update()
        self.tidy()
        self.app.save()

    def pet_gone(self, pet_id: str) -> None:
        for who in [w for w, p in self.pets.items() if p.kind == pet_id]:
            self.send_home(who)
