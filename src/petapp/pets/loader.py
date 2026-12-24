"""Reads a pet folder: pet.json and sheet.png (or sheet.webp for ours). Data only, never code, and never trusted."""
import json
import math
import struct
from dataclasses import dataclass, replace
from pathlib import Path

from petapp.engine.clips import STAND_IN, Clip
from petapp.pets import labels

FORMAT = 1
OWNERS = ("mine", "free", "other")     # made it myself, free to share, someone else's
MOVES = ("idle", *STAND_IN)


class PetError(Exception):
    """The pet can't be used. The message is written for the user."""


@dataclass(frozen=True)
class PetFiles:
    id: str
    name: str
    sheet: Path
    cell: tuple[int, int]
    columns: int
    points: float  # screen points per picture pixel
    clips: dict[str, Clip]
    number: int = 0
    ink: str = "teal"
    shape: str = "circle"
    artist: str = ""
    licence: str = ""
    owner: str = "other"
    link: str = ""

    def scaled(self, by: float) -> "PetFiles":
        """The same pet, drawn larger or smaller."""
        return replace(self, points=self.points * by)

    # sizes in screen points
    @property
    def half(self) -> float:
        return self.cell[0] * self.points * 0.3

    @property
    def tall(self) -> float:
        return (self.clips["idle"].ground - self.clips["idle"].top) * self.points

    @property
    def reach(self) -> float:
        return self.clips["climb"].reach * self.points if "climb" in self.clips else self.half

    @property
    def hang_length(self) -> float:
        c = self.clips.get("hang")
        return (c.ground - c.top) * self.points if c else self.tall

    @property
    def big(self) -> Path:
        return self.sheet.with_name("big.webp")

    @property
    def pictures(self) -> int:
        return max(c.first + len(c.ms) for c in self.clips.values())


def line(text: object, most: int) -> str:
    """One short line of plain text."""
    return " ".join("".join(c if c.isprintable() else " " for c in str(text or "")).split())[:most]


def whole(value: object, low: int, high: int) -> int:
    n = int(value)
    if not low <= n <= high:
        raise ValueError(f"{n} is out of range")
    return n


def understand(d: dict, sheet: Path, pet_id: str) -> PetFiles:
    """Checks every number, and drops everything we don't know."""
    w, h = d["cell"]
    w, h = whole(w, 1, 1024), whole(h, 1, 1024)
    points = float(d["points"])
    if not (math.isfinite(points) and 0 < points <= 20 and w * points <= 1200 and h * points <= 1200):
        raise ValueError("the size makes no sense")
    clips = {}
    for k in MOVES:
        if (c := d["clips"].get(k)) and c["ms"]:
            clips[k] = Clip(whole(c["first"], 0, 5000), tuple(max(20, min(60_000, int(m))) for m in c["ms"][:600]),
                            whole(c["ground"], 1, h), whole(c["top"], 0, h - 1), whole(c.get("reach", 0), 0, w))
            if clips[k].top >= clips[k].ground:
                raise ValueError("upside down")
    number = whole(d.get("number", 0), 0, 9999)
    ink, shape = labels.look(number, str(d.get("ink")), str(d.get("shape")))
    credit = d.get("credit") if isinstance(d.get("credit"), dict) else {}
    link = line(credit.get("link"), 300)
    return PetFiles(pet_id, line(d["name"], 28) or "Pet", sheet, (w, h), whole(d["columns"], 1, 200), points, clips,
                    number, ink, shape, line(credit.get("artist"), 60), line(credit.get("licence"), 60),
                    credit.get("owner") if credit.get("owner") in OWNERS else "other",
                    link if link.startswith("https://") else "")


def picture_size(sheet: Path) -> tuple[int, int]:
    """Read from the first bytes of a PNG or WebP, without opening the whole picture."""
    with open(sheet, "rb") as f:
        start = f.read(30)
    if start[:4] == b"RIFF" and start[8:16] == b"WEBPVP8X":
        return int.from_bytes(start[24:27], "little") + 1, int.from_bytes(start[27:30], "little") + 1
    if start[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a picture we know")
    return struct.unpack(">II", start[16:24])


def load_pet(folder: Path, pet_id: str) -> PetFiles:
    try:
        d = json.loads((folder / "pet.json").read_text("utf-8"))
        if d["format"] != FORMAT:
            raise PetError(f"{line(d.get('name'), 28) or folder.name} was made for a different version of the app.")
        ours = folder / "sheet.webp"
        pet = understand(d, ours if ours.exists() else folder / "sheet.png", pet_id)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError) as e:
        raise PetError(f"{folder.name} is damaged and can't be opened.") from e
    try:
        wide, high = picture_size(pet.sheet)
        there = min(high // pet.cell[1] * pet.columns, 5000) if wide >= pet.columns * pet.cell[0] else 0
    except (OSError, ValueError, struct.error):
        there = 0
    if "idle" not in pet.clips or there == 0:
        raise PetError(f"{pet.name} is missing its pictures.")
    if (gone := pet.pictures - there) > 0:
        raise PetError(f"{pet.name} is missing {gone} picture{'s' if gone > 1 else ''}.")
    return pet
