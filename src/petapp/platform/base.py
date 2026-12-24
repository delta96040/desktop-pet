"""What each system file must provide."""
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from petapp.engine.world import Window


@dataclass(frozen=True)
class Item:
    """One line in a menu. No action makes it a heading; no text makes it a gap."""
    text: str = ""
    action: Callable[[], None] | None = None
    ticked: bool = False


class System(Protocol):
    USUAL_APPS: list[str]                                           # pets stay hidden in these at first
    HIDE_KEYS: str                                                  # how the hide shortcut is written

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
    def hide_hotkey(self, pressed: Callable[[], None]) -> bool: ...  # works from any app. False if taken
    def popup(self, items: list[Item], x: float, y: float) -> bool: ...  # False means "use Qt's menu"
