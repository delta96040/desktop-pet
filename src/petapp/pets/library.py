"""Every pet there is: the ones that come with the app, and the user's own."""
import json
import re
import shutil
import tempfile
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

from petapp import paths
from petapp.pets import labels
from petapp.pets.loader import PetError, PetFiles, load_pet
from petapp.pets.pack import describe, unpack, write_pack

OWN = "own-"        # starts the id of every pet the user added
LOOKS = {"drawn": "pets", "toy": "toys"}      # how our pets are drawn, and where each set of pictures is


@dataclass(frozen=True)
class Entry:
    id: str
    folder: Path
    name: str
    pet: PetFiles | None
    problem: str = ""

    @property
    def own(self) -> bool:
        return self.id.startswith(OWN)

    @property
    def kind(self) -> str:
        return labels.kind(self.pet.number) if self.pet and not self.own else ""


class Library:
    def __init__(self, style: str = "drawn") -> None:
        self.style = style
        self.own_place = paths.user_data() / "pets"
        self.backups = paths.user_data() / "backups"
        self.entries: dict[str, Entry] = {}
        self.refresh()

    def refresh(self) -> None:
        ours = sorted((p.parent for p in (paths.resources() / LOOKS[self.style]).glob("*/pet.json")), key=lambda f: f.name)
        entries = sorted((self.look(f, f.name) for f in ours), key=lambda e: e.pet.number if e.pet else 0)
        if self.own_place.is_dir():
            entries += [self.look(f, f.name) for f in sorted(self.own_place.iterdir())
                        if f.is_dir() and not f.is_symlink() and f.name.startswith(OWN)]
        self.entries = {e.id: e for e in entries}

    @staticmethod
    def look(folder: Path, pet_id: str) -> Entry:
        try:
            pet = load_pet(folder, pet_id)
            return Entry(pet_id, folder, pet.name, pet)
        except PetError as e:
            try:
                name = str(json.loads((folder / "pet.json").read_text("utf-8"))["name"])[:28]
            except (OSError, ValueError, KeyError, TypeError, RecursionError):
                name = pet_id.removeprefix(OWN).replace("-", " ").capitalize()
            return Entry(pet_id, folder, name, None, str(e))

    # adding
    @staticmethod
    def bench() -> Path:
        """An empty folder to build a pet in, beside the others so that keeping it is one quick move."""
        place = paths.user_data() / "making"
        place.mkdir(exist_ok=True)
        return Path(tempfile.mkdtemp(dir=place))

    @staticmethod
    def clear_bench() -> None:
        shutil.rmtree(paths.user_data() / "making", ignore_errors=True)

    def keep(self, folder: Path, name: str, ink: str, owner: str, artist: str) -> str:
        """Moves a finished pet from the bench onto the shelf, and puts a copy away for repairs."""
        pet = load_pet(folder, "new")
        shape = labels.SHAPES[len(self.entries) % 4]
        pet = replace(pet, name=name.strip()[:28] or pet.name, ink=ink, shape=shape, number=0, owner=owner, artist=artist.strip()[:60])
        (folder / "pet.json").write_text(json.dumps(describe(pet), ensure_ascii=False), "utf-8")
        pet_id = self.free_id(pet.name)
        self.own_place.mkdir(exist_ok=True)
        folder.rename(self.own_place / pet_id)
        self.entries[pet_id] = entry = self.look(self.own_place / pet_id, pet_id)
        self.backups.mkdir(exist_ok=True)
        write_pack(entry.pet, self.backups / f"{pet_id}.petpack")
        return pet_id

    def free_id(self, name: str) -> str:
        plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
        base = OWN + (re.sub(r"[^a-z0-9]+", "-", plain).strip("-") or "pet")
        n, pet_id = 1, base
        while (self.own_place / pet_id).exists():
            n += 1
            pet_id = f"{base}-{n}"
        return pet_id

    # looking after them
    def can_repair(self, pet_id: str) -> bool:
        return (self.backups / f"{pet_id}.petpack").is_file()

    def repair(self, pet_id: str) -> None:
        """Puts back the copy made when it was added."""
        entry, fresh = self.entries[pet_id], self.bench()
        unpack(self.backups / f"{pet_id}.petpack", fresh)
        old = self.bench() / "old"
        entry.folder.rename(old)
        fresh.rename(entry.folder)
        shutil.rmtree(old.parent, ignore_errors=True)
        self.entries[pet_id] = self.look(entry.folder, pet_id)

    def remove(self, pet_id: str, to_trash: Callable[[Path], bool]) -> bool:
        """Only the user's own pets, and only into the Trash, so it can be undone there."""
        entry = self.entries.get(pet_id)
        if not entry or not entry.own or not to_trash(entry.folder):
            return False
        backup = self.backups / f"{pet_id}.petpack"
        if backup.exists():
            to_trash(backup)
        del self.entries[pet_id]
        return True
