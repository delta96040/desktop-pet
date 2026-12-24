"""What each system file must provide."""
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from petapp.engine.world import Window


@dataclass(frozen=True)
class Item:
    """One line in a menu. No action makes it a heading; no text makes it a gap."""
    text: str = ""
    action: Callable[[], None] | None = None
    ticked: bool = False
    more: "tuple[Item, ...]" = ()       # lines that open beside this one


@dataclass(frozen=True)
class Keys:
    """A shortcut: the key's own number on this system, which other keys go with it, and how it's written."""
    code: int
    mods: int
    text: str

    @classmethod
    def read(cls, saved: object) -> "Keys | None":
        d = saved if isinstance(saved, dict) else {}
        code, mods, text = d.get("code"), d.get("mods"), d.get("text")
        if type(code) is int and type(mods) is int and isinstance(text, str) and 0 <= code < 256 and 0 < mods < 1 << 16 and 0 < len(text) <= 40:
            return cls(code, mods, text)
        return None

    def as_dict(self) -> dict:
        return {"code": self.code, "mods": self.mods, "text": self.text}


class System(Protocol):
    USUAL_APPS: list[str]                                           # pets stay hidden in these at first
    HIDE_KEYS: Keys                                                 # the hide shortcut, until the user picks another
    MODS: list[tuple[str, int, str]]                                # Qt's name for a modifier, its number here, how it's written
    JOIN: str                                                       # what goes between them, such as "+"

    def start(self) -> None: ...                                    # run without a Dock or taskbar icon
    def come_forward(self) -> None: ...                             # when the user opened one of our windows
    def float_on_top(self, handle: int) -> None: ...                # above other windows, on every desktop
    def pass_clicks(self, handle: int, on: bool) -> None: ...       # let the mouse through, or not
    def reduce_motion(self) -> bool: ...
    def windows(self) -> list[Window]: ...                          # ordinary windows on screen, front to back
    def button_down(self) -> bool: ...                              # is the main mouse button held?
    def keys_pressed(self) -> int: ...                              # a count that only grows. Never which keys
    def idle_seconds(self) -> float: ...
    def full_screen(self) -> bool: ...
    def front_app(self) -> str: ...                                 # its id, or "" if unknown
    def hide_hotkey(self, pressed: Callable[[], None], keys: Keys) -> bool: ...  # works from any app. False if taken
    def play(self, sound: Path) -> None: ...                        # a short sound, without waiting
    def running_apps(self) -> list[tuple[str, str]]: ...            # (id, name) of the apps open now
    def app_name(self, app: str) -> str: ...                        # its name, from its id
    def at_login(self) -> bool | None: ...                          # does it open at login? None if it can't
    def set_at_login(self, on: bool) -> bool: ...                   # False if the system refused
    def popup(self, items: list[Item], x: float, y: float) -> bool: ...  # False means "use Qt's menu"
