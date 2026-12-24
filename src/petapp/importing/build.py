"""Puts a draft into the shape the app plays: pet.json, sheet.png and big.webp in one folder."""
import json
import math
from dataclasses import replace
from pathlib import Path

from PIL import Image, ImageOps

from petapp.importing.draft import Draft
from petapp.importing.motion import fill_in, foot
from petapp.importing.pictures import Frame, visible
from petapp.pets.loader import FORMAT

TALL, WIDE = 110, 170          # screen points a pet may take up, standing
SHARP = 2                      # pixels for every point
SMALL_ART = 64                 # shorter than this is pixel art, which must stay crisp
MOST_CELL = 900                # pixels
MOST_PICTURES = 40             # in one move
COLUMNS = 12
BIG, BIG_TALL = ("idle", "sit", "happy", "sleep"), 460


def shorten(frames: list[Frame]) -> list[Frame]:
    """Long animations lose some pictures but keep their speed."""
    n = len(frames)
    if n <= MOST_PICTURES:
        return frames
    marks = [i * n // MOST_PICTURES for i in range(MOST_PICTURES + 1)]
    return [replace(frames[a], ms=sum(f.ms for f in frames[a:b])) for a, b in zip(marks, marks[1:])]


def planted(frames: list[Frame]) -> list[Frame]:
    """Gives every picture of a move the same ground point, so it doesn't jitter."""
    if all(f.anchor for f in frames):
        return frames
    boxes = [visible(f.image) for f in frames]
    x = (min(b[0] for b in boxes) + max(b[2] for b in boxes)) / 2
    return [replace(f, anchor=(x, max(b[3] for b in boxes))) for f in frames]


def mirrored(f: Frame) -> Frame:
    return replace(f, image=ImageOps.mirror(f.image), anchor=(f.image.width - f.anchor[0], f.anchor[1]))


def moves(draft: Draft) -> dict[str, list[Frame]]:
    """Every move, planted, facing right and at the final size. Used for the preview too."""
    clips = {m: planted([f for f in shorten(frames) if visible(f.image)]) for m, frames in draft.clips().items()}
    clips = {m: f for m, f in clips.items() if f}
    if draft.faces_left:
        clips = {m: [mirrored(f) for f in frames] for m, frames in clips.items()}
    x0, y0, x1, y1 = visible(clips["idle"][0].image)
    high, wide = y1 - y0, x1 - x0
    biggest = max(max(f.image.size) for frames in clips.values() for f in frames)
    k = min(1.0, SHARP * TALL / high, SHARP * WIDE / wide, MOST_CELL / 2 / biggest)
    if k == 1 and max(high, wide) <= SMALL_ART:
        k = max(1, min(SHARP * TALL // high, SHARP * WIDE // wide, MOST_CELL // 2 // biggest))
    clips = {m: [f.scaled(k) for f in frames] for m, frames in clips.items()}
    drawn = len(clips) > 2 or draft.kind == "shimeji"
    return fill_in(clips, drawn)


def build(draft: Draft, folder: Path, about: dict) -> None:
    """Write the pet. about holds name, ink, shape and credit."""
    clips = moves(draft)
    spans = {}                                     # each picture's box, measured from its ground point
    for m, frames in clips.items():
        spans[m] = []
        for f in frames:
            (ax, ay), b = foot(f), visible(f.image) or (0, 0, 1, 1)
            spans[m].append((b[0] - ax, b[1] - ay, b[2] - ax, b[3] - ay))
    every = [s for line in spans.values() for s in line]
    half = math.ceil(max(max(-s[0], s[2]) for s in every)) + 1
    above, below = math.ceil(max(1, -min(s[1] for s in every))) + 1, math.ceil(max(0, max(s[3] for s in every))) + 1
    cell = (min(2 * half, MOST_CELL), min(above + below, MOST_CELL))

    count = sum(len(f) for f in clips.values())
    sheet = Image.new("RGBA", (cell[0] * COLUMNS, cell[1] * math.ceil(count / COLUMNS)))
    table, n = {}, 0
    for m, frames in clips.items():
        lowest = max(s[3] for s in spans[m])
        highest = min(s[1] for s in spans[m])
        drawn_hanging = m == "hang" and lowest > -highest      # its ground point is the ceiling, so most of it is below
        ground, top = (above + lowest, above) if drawn_hanging else (above, above + highest)
        table[m] = {"first": n, "ms": [f.ms for f in frames], "ground": round(ground), "top": max(0, round(top)),
                    "reach": max(1, round(max(s[2] for s in spans[m])))}
        for f in frames:
            ax, ay = foot(f)
            one = Image.new("RGBA", cell)
            one.paste(f.image, (round(half - ax), round(above - ay)))
            sheet.paste(one, (n % COLUMNS * cell[0], n // COLUMNS * cell[1]))
            n += 1

    b = visible(clips["idle"][0].image)
    points = min(TALL / (b[3] - b[1]), WIDE / (b[2] - b[0]), 8)
    folder.mkdir(parents=True, exist_ok=True)
    sheet.save(folder / "sheet.png", optimize=True)
    portraits(clips, folder / "big.webp")
    data = {"format": FORMAT, **about, "cell": list(cell), "columns": COLUMNS, "points": round(points, 4), "clips": table}
    (folder / "pet.json").write_text(json.dumps(data, ensure_ascii=False), "utf-8")


def portraits(clips: dict[str, list[Frame]], file: Path) -> None:
    """Large stills for the label and the app's windows, side by side on the same ground."""
    stills = [clips[m][len(clips[m]) // 4 if m == "happy" else 0] for m in BIG]
    boxes = [visible(f.image) for f in stills]
    w, h = max(b[2] - b[0] for b in boxes), max(b[3] - b[1] for b in boxes)
    k = min(BIG_TALL / h, BIG_TALL / w)
    crisp = h <= 2 * SHARP * TALL and k >= 1.5 and _blocky(stills[0].image)
    strip = Image.new("RGBA", (round(w * k) * len(BIG), round(h * k)))
    for i, (f, b) in enumerate(zip(stills, boxes)):
        size = max(1, round((b[2] - b[0]) * k)), max(1, round((b[3] - b[1]) * k))
        im = f.image.crop(b).resize(size, Image.Resampling.NEAREST if crisp else Image.Resampling.LANCZOS)
        strip.paste(im, (round(w * k) * i + (round(w * k) - size[0]) // 2, strip.height - size[1]))
    strip.save(file, quality=90, method=4)


def _blocky(im: Image.Image) -> bool:
    """Pixel art that was enlarged: halving and doubling it changes nothing."""
    small = im.crop((0, 0, im.width // 2 * 2, im.height // 2 * 2))
    half = small.resize((small.width // 2, small.height // 2), Image.Resampling.NEAREST)
    return half.resize(small.size, Image.Resampling.NEAREST).tobytes() == small.tobytes()
