"""Reads a pet folder: pet.json and sheet.png. Data only, never code."""
import json
from dataclasses import dataclass
from pathlib import Path

from petapp.engine.clips import Clip

FORMAT = 1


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


def load_pet(folder: Path, pet_id: str) -> PetFiles:
    try:
        d = json.loads((folder / "pet.json").read_text("utf-8"))
        if d["format"] != FORMAT:
            raise PetError(f"{d.get('name', folder.name)} was made for a different version of the app.")
        clips = {k: Clip(int(c["first"]), tuple(max(20, int(m)) for m in c["ms"]), int(c["ground"]), int(c["top"]),
                         int(c.get("reach", 0)))
                 for k, c in d["clips"].items() if c["ms"]}
        w, h = d["cell"]
        pet = PetFiles(pet_id, str(d["name"]), folder / "sheet.png", (int(w), int(h)),
                       int(d["columns"]), float(d["points"]), clips)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        raise PetError(f"{folder.name} is damaged and can't be opened.") from e
    if "idle" not in clips or not pet.sheet.is_file():
        raise PetError(f"{pet.name} is missing some of its pictures.")
    return pet
