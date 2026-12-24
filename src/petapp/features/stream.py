"""Twitch chat: reading its lines, and who has a pet out. Nothing about viewers is ever saved."""
import re
import zlib
from dataclasses import dataclass, field

from petapp.features.messages import tidy

MOSTS, QUIETS = (5, 10, 15, 20), (5, 10, 20, 30)         # viewers' pets at once, and minutes of silence before one goes home
SETTLED = 60.0          # someone this quiet may make room for a new viewer
ORDERS = {"!walk": "Walk", "!climb": "Climb", "!dance": "Dance", "!sit": "Sit", "!sleep": "Sleep"}
BOTS = {"nightbot", "streamelements", "streamlabs", "moobot", "fossabot", "wizebot", "sery_bot", "soundalerts", "kofistreambot"}


def channel_of(text: str) -> str:
    """The channel's name from whatever was typed or pasted, or "" if it can't be one."""
    name = re.sub(r"^(https?://)?([a-z]+\.)?twitch\.tv/", "", text.strip().lower()).lstrip("#@").split("/")[0].split("?")[0]
    return name if re.fullmatch(r"[a-z0-9_]{1,25}", name) else ""


@dataclass(frozen=True)
class Line:
    command: str
    who: str = ""
    name: str = ""
    text: str = ""


def read(raw: str) -> Line:
    """One line of chat: @tags :who!who@who COMMAND #channel :text"""
    tags, rest = {}, raw.strip("\r\n")
    if rest.startswith("@"):
        found, _, rest = rest[1:].partition(" ")
        tags = dict(t.partition("=")[::2] for t in found.split(";"))
    who = ""
    if rest.startswith(":"):
        who, _, rest = rest[1:].partition(" ")
        who = who.partition("!")[0].lower()
    rest, _, text = rest.partition(" :")
    name = "".join(c for c in tidy(tags.get("display-name", "")) if c.isprintable())[:25].strip()
    return Line(rest.partition(" ")[0].upper(), who, name or who, text)


@dataclass
class Guests:
    """Which viewers have a pet out, and when each was last heard."""
    most: int = 10
    quiet: int = 10
    heard: dict[str, float] = field(default_factory=dict)
    barred: set[str] = field(default_factory=set)         # sent away by you, until you disconnect

    @classmethod
    def saved(cls, d: dict) -> "Guests":
        return cls(d.get("most") if d.get("most") in MOSTS else 10, d.get("quiet") if d.get("quiet") in QUIETS else 10)

    def welcome(self, who: str, now: float) -> tuple[bool, str]:
        """Someone spoke. May they have a pet, and who has to make room for it?"""
        if not who or who in BOTS or who in self.barred:
            return False, ""
        room = ""
        if who not in self.heard and len(self.heard) >= self.most:
            room = min(self.heard, key=self.heard.get)
            if now - self.heard[room] < SETTLED:
                return False, ""
            self.heard.pop(room)
        self.heard[who] = now
        return True, room

    def gone(self, now: float) -> list[str]:
        """Quiet for too long, or more than you now allow. They are forgotten here."""
        out = [w for w, t in self.heard.items() if now - t > self.quiet * 60]
        left = sorted((w for w in self.heard if w not in out), key=self.heard.get)
        out += left[:max(0, len(left) - self.most)]
        for w in out:
            self.heard.pop(w)
        return out


def pick(who: str, pets: list[str]) -> str:
    """Always the same pet for the same viewer."""
    return pets[zlib.crc32(who.encode()) % len(pets)]
