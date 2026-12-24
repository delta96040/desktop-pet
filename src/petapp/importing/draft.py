"""Works out what a file is, and holds what we know so far about the pet inside it."""
import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from PIL import Image

from petapp.importing import shimeji
from petapp.importing.pictures import ENDINGS, Frame, cut, erase_background, read_frames, suggest_grid, visible
from petapp.importing.source import OneFile, Problem, Source, open_source

# Every move a pet can have, and what people call it
MOVES = {"idle": "Stand", "walk": "Walk", "sit": "Sit", "sleep": "Sleep", "happy": "Cheer", "held": "Picked up",
         "fall": "Fall", "climb": "Climb", "hang": "Hang", "tap": "Tap along"}

WORDS = {"idle": "idle stand standing stay wait default base normal", "walk": "walk walking run running move moving",
         "sit": "sit sitting seat", "sleep": "sleep sleeping lie nap rest sprawl", "happy": "happy jump jumping cheer dance love win",
         "held": "held drag dragged dragging pick picked grab pinched hold", "fall": "fall falling drop",
         "climb": "climb climbing wall", "hang": "hang hanging ceiling", "tap": "tap type typing work working"}


@dataclass
class Part:
    """Frames that belong together, and the move they show. No move means not used."""
    title: str
    frames: list[Frame]
    move: str = ""


@dataclass
class Draft:
    name: str
    parts: list[Part]
    kind: str                                   # "shimeji", "files" or "sheet"
    faces_left: bool = False
    missing: int = 0
    sheet: Image.Image | None = None
    grid: tuple[int, int] = (1, 1)
    others: list[str] = field(default_factory=list)      # more characters in the same pack

    def clips(self) -> dict[str, list[Frame]]:
        """The moves that were found, one set of frames each. There is always one for standing."""
        out: dict[str, list[Frame]] = {}
        for p in self.parts:
            if p.move and p.move not in out:
                out[p.move] = p.frames
        if "idle" not in out:
            out["idle"] = next(iter(out.values()), self.parts[0].frames)
        return out

    def recut(self, cols: int, rows: int) -> None:
        """The user changed the grid of a sprite sheet."""
        old = [p.move for p in self.parts]
        lines = cut(self.sheet, cols, rows)
        self.grid = cols, rows
        self.parts = [Part(f"Row {i + 1}", frames) for i, frames in enumerate(lines)]
        usual = list(MOVES)[:3]
        for i, p in enumerate(self.parts):
            p.move = old[i] if len(old) == len(lines) else usual[i] if i < len(usual) else ""


def guess_move(name: str) -> str:
    words = re.findall(r"[a-z]+", re.sub(r"([a-z])([A-Z])", r"\1 \2", name).lower())
    return next((m for w in words for m, known in WORDS.items() if w in known.split()), "")


def nice_name(raw: str) -> str:
    """crazy_frog-v2 becomes Crazy frog v2."""
    text = " ".join(re.sub(r"[_\-.]+", " ", "".join(c for c in raw if c.isprintable())).split())[:28].strip()
    return text[:1].upper() + text[1:] if text else "New pet"


def read(path: Path, which: str = "") -> Draft:
    """Look inside any file or folder. which picks one character out of several."""
    source = open_source(path)
    try:
        return _read(source, which)
    finally:
        source.close()


def _read(source: Source, which: str) -> Draft:
    if found := shimeji.sets(source):
        folders = sorted(found, key=lambda f: (-len(found[f]), f))
        folder = which if which in found else folders[0]
        moves, missing = shimeji.read_set(folder, found[folder], source)
        name = nice_name(shimeji.tidy_name(folder, source, len(found) > 1))
        return Draft(name, [Part(MOVES[m], f, m) for m, f in moves.items()], "shimeji", faces_left=True,
                     missing=missing, others=folders if len(folders) > 1 else [])

    pictures = [n for n in source if n.lower().endswith(ENDINGS)]
    if not pictures and isinstance(source, OneFile):
        pictures = list(source)                    # one file with an odd ending: let the reader decide
    if not pictures:
        inside = any(n.lower().endswith((".zip", ".rar", ".7z")) for n in source)
        raise Problem(f"{source.title} has no pictures in it", "There is another packed file inside. Unpack it, then drop that here."
                      if inside else "Drop a Shimeji pack, a GIF, a sprite sheet or one picture.")
    name = nice_name(PurePosixPath(source.title).stem)
    if len(pictures) == 1:
        return one_file(source.read(pictures[0]), PurePosixPath(pictures[0]).name, name)
    return many_files(source, pictures, name)


def one_file(data: bytes, file: str, name: str) -> Draft:
    frames = read_frames(data, file, whole=True)
    if len(frames) > 1:
        frames = [f for f in frames if visible(f.image)]
        if not frames:
            raise Problem(f"{file} is empty", "Every picture in it is see-through. Try another file.")
        return Draft(name, [Part(file, clear_all(frames), "idle")], "files")
    small = frames[0].scaled(min(1, 2048 / max(frames[0].image.size))).image
    picture = erase_background(small)
    if not visible(picture):
        raise Problem(f"{file} is empty", "The whole picture is see-through. Try another file.")
    draft = Draft(name, [], "sheet", sheet=picture)
    cols, rows = suggest_grid(picture)
    draft.recut(cols, rows)
    return draft


def clear_all(frames: list[Frame]) -> list[Frame]:
    """Remove a plain background from an animation, but only if it can be removed from every frame."""
    first = erase_background(frames[0].image)
    if first is frames[0].image:
        return frames
    clear = [erase_background(f.image) for f in frames[:120]]
    return [Frame(c, f.ms, f.anchor) for c, f in zip(clear, frames)]


def many_files(source: Source, pictures: list[str], name: str) -> Draft:
    """Several pictures: walk1.png and walk2.png belong together, and every GIF is a move of its own."""
    groups: dict[str, list[tuple[int, str]]] = {}
    for n in pictures[:400]:
        p = PurePosixPath(n)
        m = re.match(r"(.*?)[ _\-(]*(\d+)\)?$", p.stem)
        stem, number = (m[1], int(m[2])) if m else (p.stem, 0)
        if not stem and str(p.parent) != ".":
            stem = p.parent.name                   # walk/1.png, walk/2.png
        groups.setdefault(stem.lower() or "pictures", []).append((number, n))
    parts, taken = [], set()
    for title, files in list(groups.items())[:40]:
        frames = [f for _, n in sorted(files)[:120] for f in read_frames(source.read(n), PurePosixPath(n).name) if visible(f.image)]
        if frames:
            move = guess_move(title)
            parts.append(Part(title, clear_all(frames), "" if move in taken else move))
            taken.add(move)
    if not parts:
        raise Problem(f"{source.title} is empty", "Every picture in it is see-through. Try another file.")
    if "idle" not in taken:
        spare = next((p for p in parts if not p.move), None)
        if spare:
            spare.move = "idle"
    return Draft(name, parts, "files")
