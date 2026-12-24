"""Moves the artist didn't draw. Made by squashing, tilting and lifting the pictures there are."""
import math
from dataclasses import replace

from PIL import Image

from petapp.importing.pictures import Frame, visible

WAVE = lambda t: math.sin(2 * math.pi * t)

# move: (pictures, milliseconds each, how it looks at time t from 0 to 1 as width, height, tilt, lift)
MADE = {
    "idle": (8, 230, lambda t: (1 - 0.012 * WAVE(t), 1 + 0.022 * WAVE(t), 0, 0)),
    "walk": (8, 80, lambda t: (1, 1 - 0.03 * abs(WAVE(t)) + 0.03, 6 * WAVE(t), 0.06 * abs(WAVE(t)))),
    "sit": (8, 260, lambda t: (1.07, 0.88 + 0.015 * WAVE(t), 0, 0)),
    "sleep": (8, 380, lambda t: (1.14, 0.72 + 0.03 * WAVE(t), 0, 0)),
    "happy": (8, 90, lambda t: (1.05 - 0.1 * abs(WAVE(t / 2)), 0.93 + 0.13 * abs(WAVE(t / 2)), 0, 0.2 * abs(WAVE(t / 2)))),
    "held": (6, 110, lambda t: (0.96, 1.05, 4 * WAVE(t), 0)),
    "fall": (4, 80, lambda t: (0.94, 1.08, 6 * WAVE(t), 0)),
    "climb": (8, 110, lambda t: (0.97, 1.03, -9 + 4 * WAVE(t), 0.03 * abs(WAVE(t)))),
    "hang": (6, 260, lambda t: (0.94, 1.08, 3 * WAVE(t), 0)),
}
FROM = {"held": "fall", "fall": "held", "sleep": "sit", "tap": "idle"}      # the nearest thing to start from


def foot(frame: Frame) -> tuple[float, float]:
    if frame.anchor:
        return frame.anchor
    x0, _, x1, y1 = visible(frame.image)
    return (x0 + x1) / 2, y1


def shaped(f: Frame, wide: float, high: float, tilt: float, lift: float) -> Frame:
    """The picture, changed around its feet, with room so nothing is cut off."""
    ax, ay = foot(f)
    w, h = max(1, round(f.image.width * wide)), max(1, round(f.image.height * high))
    im, ax, ay = f.image.resize((w, h), Image.Resampling.BICUBIC), ax * wide, ay * high
    if tilt:
        pad = math.ceil(max(w, h) * 0.25)
        room = Image.new("RGBA", (w + 2 * pad, h + 2 * pad))
        room.paste(im, (pad, pad))
        ax, ay = ax + pad, ay + pad
        im = room.convert("RGBa").rotate(tilt, Image.Resampling.BICUBIC, center=(ax, ay)).convert("RGBA")
    return Frame(im, f.ms, (ax, ay + lift * f.image.height))


def fill_in(clips: dict[str, list[Frame]], drawn: bool) -> dict[str, list[Frame]]:
    """Adds every missing move. drawn: the artist made real moves, so standing still is left as it is."""
    out = dict(clips)
    for move, (n, ms, look) in MADE.items():
        if move in clips and not (move == "idle" and not drawn and len(clips["idle"]) == 1):
            continue
        near = clips.get(FROM.get(move, "idle"), clips["idle"])
        already = move in ("sleep", "held", "fall") and near is not clips["idle"]
        if move == "climb" and "walk" in clips:
            near = clips["walk"]
        if already:
            out[move] = near                       # sitting is close enough to sleeping to use as it is
            continue
        base = near if len(near) > 1 else near * n
        base = [base[i * len(base) // min(12, len(base))] for i in range(min(12, len(base)))]
        out[move] = [replace(shaped(f, *look(i / len(base))), ms=ms if len(near) == 1 else min(400, max(40, f.ms)))
                     for i, f in enumerate(base)]
    return out
