"""Render pets to the picture sheets the app plays. Needs Google Chrome.

  python art/bake.py 2                bake pet number 2 into the app, in the Drawn look
  python art/bake.py --toy 2          the same pet in the Toy look
  python art/bake.py --look out.png 1 2 5     one contact sheet, to check by eye
"""
import argparse
import json
import math
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
PLACES = {"drawn": ROOT / "src/petapp/resources/pets", "toy": ROOT / "src/petapp/resources/toys"}
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SIZE = 330            # pixels for one square frame, before trimming. Drawn 1:1 on a Retina screen
UNIT = 280 / 2.75     # pixels for one unit of the 3D world
POINTS = 0.5          # screen points per pixel, which makes a pet about 110 points tall
COLS = 12
TAU = 2 * math.pi
FRONT, SIDE = -0.3, 0.95

# name: (pose, turn, frames, seconds in one loop, frames with eyes shut)
CLIPS = {
    "idle": (0, FRONT, 24, TAU, (9, 20)),
    "walk": (1, SIDE, 12, TAU / 7, ()),
    "happy": (2, FRONT, 12, TAU / 4.5, None),
    "sleep": (3, FRONT, 12, TAU / 1.4, None),
    "sit": (4, FRONT, 12, TAU / 2, (7,)),
    "held": (5, FRONT, 12, TAU / 5, ()),
    "fall": (6, FRONT, 6, TAU / 16, ()),
    "climb": (7, 1.35, 12, TAU / 5, ()),
    "hang": (8, FRONT, 12, TAU / 2, (5,)),
    "tap": (9, FRONT, 6, TAU / 12, ()),
}
# Drawn animation holds each picture longer: half the pictures, and half the memory
FEWER = {"idle": (12, (4, 10)), "walk": (8, ()), "happy": (6, None), "sleep": (6, None), "sit": (6, (3,)), "held": (6, ()),
         "fall": (4, ()), "climb": (6, ()), "hang": (6, (2,)), "tap": (4, ())}
BLINK_MS = 130
INK = (35, 28, 40)
# Flat paint: one shadow colour with a hard edge, no shine, no soft light
FLAT = [("smoothstep(.36,.66,df*mix(.72,1.,sh))", "smoothstep(.455,.475,df*mix(.8,1.,sh))"),
        ("vec3(.50,.43,.60),vec3(1.04,1.,.95)", "vec3(.70,.62,.80),vec3(1.06,1.04,1.)"),
        ("mix(.62,1.,ao)", "mix(.93,1.,ao)"), ("o+=c*pow(f,2.5)*.35*max(n.y+.3,0.)", "o+=0."), ("o+=sp*.16", "o+=0."),
        ("o+=smoothstep(.25,.9,sp)*.55", "o+=smoothstep(.80,.84,sp)*.7"),
        ("smoothstep(.80,.93,f)", "smoothstep(.86,.90,f)")]
HAND_TOP = 2.02       # height of raised hands in the 3D world, see pose 8 in pets3d.js

# Large stills for the app's own windows, in this order: (pose, turn, time, eyes shut)
BIG, BIG_SIZE = {"idle": (0, FRONT, 0.6, 0), "sit": (4, FRONT, 0.6, 0), "happy": (2, FRONT, 0.35, 1), "sleep": (3, FRONT, 0.6, 1)}, 708


def clips(look: str) -> dict[str, tuple]:
    return CLIPS if look == "toy" else {k: (p, y, FEWER[k][0], s, FEWER[k][1]) for k, (p, y, _n, s, _shut) in CLIPS.items()}


def paint(look: str) -> str:
    """The drawing code for this look."""
    js = (ROOT / "art/pets3d.js").read_text()
    for a, b in FLAT if look == "drawn" else ():
        assert js.count(a) == 1, a
        js = js.replace(a, b)
    return js


def outline(im: Image.Image, wide: int) -> Image.Image:
    """An ink line round the outside, and nowhere under it, so see-through pets stay see-through."""
    solid = im.getchannel("A").point(lambda a: 255 * (a > 40))
    ring = ImageChops.subtract(solid.filter(ImageFilter.MaxFilter(2 * wide + 1)), solid.filter(ImageFilter.MinFilter(3)))
    out = Image.new("RGBA", im.size, (*INK, 0))
    out.putalpha(ring.filter(ImageFilter.GaussianBlur(0.7)))
    out.alpha_composite(im)
    return out


def frames(look: str) -> list[tuple[str, int, float, float, int]]:
    """Every picture to draw: (clip, pose, turn, time, eyes shut)."""
    out = []
    for name, (pose, turn, n, secs, shut) in clips(look).items():
        for i in range(n):
            closed = 1 if shut is None or i in shut else 0
            out.append((name, pose, turn, i * secs / n, closed))
    return out


def render(jobs: list[tuple[int, int, float, float, int]], size: int, cols: int, view: float = SIZE / UNIT,
           look: str = "toy") -> Image.Image:
    """Draw (pet, pose, turn, time, shut) jobs in a grid with a see-through background."""
    rows = math.ceil(len(jobs) / cols)
    page = f"""<!doctype html><body style="margin:0"><script>{paint(look)}
    {json.dumps(jobs)}.forEach(([pet,pose,yaw,t,shut],i)=>{{const c=document.createElement('canvas');c.width=c.height={size};
    c.style.cssText=`position:absolute;left:${{i%{cols}*{size}}}px;top:${{Math.floor(i/{cols})*{size}}}px`;
    document.body.append(c);draw3d(c,pet,{{pose,yaw,t,shut,view:{view}}});}});</script>"""
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "p.html").write_text(page)
        shot = Path(tmp) / "s.png"
        subprocess.run(
            [CHROME, "--headless=new", "--use-angle=metal", "--enable-gpu", "--hide-scrollbars",
             "--default-background-color=00000000", f"--user-data-dir={tmp}/profile",
             f"--window-size={cols * size},{rows * size}", "--virtual-time-budget=4000",
             f"--screenshot={shot}", (Path(tmp) / "p.html").as_uri()],
            check=True, timeout=55, capture_output=True)
        return Image.open(shot).convert("RGBA").copy()


def names() -> list[str]:
    line = next(x for x in (ROOT / "art/pets3d.js").read_text().splitlines() if x.startswith("const NAMES="))
    return json.loads(line.split("=", 1)[1].rstrip(";").replace("'", '"'))


def hands(pet: int, cell: Image.Image, box: tuple[int, int, int, int]) -> int:
    """Where a hanging pet holds on. Ears, hats and things it carries may be higher."""
    if pet in (4, 20, 24, 29):                                  # no arms to raise: held by the top
        return box[1]
    if pet == 30:                                               # claws, which are its outermost parts
        edge = round((box[2] - box[0]) * 0.12)
        return cell.crop((box[0], 0, box[0] + edge, SIZE)).getchannel("A").point(lambda a: 255 * (a > 8)).getbbox()[1]
    return round(SIZE / 2 - (HAND_TOP - 1.17) * UNIT)           # the pose puts everyone else's hands here


def bake(pet: int, look: str) -> None:
    todo = frames(look)
    grid = render([(pet, *f[1:]) for f in todo], SIZE, COLS, look=look)
    cells = [grid.crop((i % COLS * SIZE, i // COLS * SIZE, i % COLS * SIZE + SIZE, i // COLS * SIZE + SIZE))
             for i in range(len(todo))]
    if look == "drawn":
        cells = [outline(c, 3) for c in cells]
    boxes = [c.getchannel("A").point(lambda a: 255 * (a > 8)).getbbox() for c in cells]
    missing = [todo[i][0] for i, b in enumerate(boxes) if not b]
    assert not missing, f"empty pictures in {missing}"
    edge = [todo[i][0] for i, b in enumerate(boxes) if min(b[:2]) <= 0 or max(b[2:]) >= SIZE]
    assert not edge, f"cut off at the edge in {sorted(set(edge))}"

    # One trimmed cell size for all frames, kept centred so that mirroring stays in place
    half = max(max(SIZE / 2 - b[0], b[2] - SIZE / 2) for b in boxes)
    left, right = math.floor(SIZE / 2 - half) - 1, math.ceil(SIZE / 2 + half) + 1
    top, bottom = min(b[1] for b in boxes) - 1, max(b[3] for b in boxes) + 1
    w, h = right - left, bottom - top
    sheet = Image.new("RGBA", (w * COLS, h * math.ceil(len(cells) / COLS)))
    for i, c in enumerate(cells):
        sheet.paste(c.crop((left, top, right, bottom)), (i % COLS * w, i // COLS * h))

    made, start = {}, 0
    for name, (_pose, _turn, n, secs, shut) in clips(look).items():
        ms = [round(1000 * secs / n)] * n
        for i in shut or ():
            ms[i] = BLINK_MS
        feet = max(b[3] for b in boxes[start:start + n]) - top
        high = min(b[1] for b in boxes[start:start + n]) - top
        if name == "hang":
            high = hands(pet, cells[start], boxes[start]) - top
        reach = max(b[2] for b in boxes[start:start + n]) - SIZE // 2
        made[name] = {"first": start, "ms": ms, "ground": feet, "top": high, "reach": reach}
        start += n

    name = names()[pet]
    folder = PLACES[look] / name.lower().replace(" ", "-")
    folder.mkdir(parents=True, exist_ok=True)
    sheet.save(folder / "sheet.webp", quality=90, alpha_quality=100, method=6)
    (folder / "pet.json").write_text(json.dumps({
        "format": 1, "name": name, "number": pet, "cell": [w, h], "columns": COLS, "points": round(POINTS, 5),
        "clips": made,
        "credit": {"artist": "The project", "licence": "CC BY 4.0", "owner": "mine", "made": "Rendered from art/pets3d.js"},
    }, indent=1) + "\n")
    kb = (folder / "sheet.webp").stat().st_size // 1024
    print(f"{name}: {len(cells)} pictures, cell {w}x{h}, {kb} KB on disk, {w * h * 4 * len(cells) / 1e6:.0f} MB when loaded")


def bake_big(pet: int, look: str) -> None:
    grid = render([(pet, *b) for b in BIG.values()], BIG_SIZE, len(BIG), look=look)
    cells = [grid.crop((i * BIG_SIZE, 0, (i + 1) * BIG_SIZE, BIG_SIZE)) for i in range(len(BIG))]
    if look == "drawn":
        cells = [outline(c, 5) for c in cells]
    boxes = [c.getchannel("A").point(lambda a: 255 * (a > 8)).getbbox() for c in cells]
    x0, y0, x1, y1 = min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)
    strip = Image.new("RGBA", ((x1 - x0) * len(BIG), y1 - y0))
    for i, c in enumerate(cells):
        strip.paste(c.crop((x0, y0, x1, y1)), (i * (x1 - x0), 0))
    out = PLACES[look] / names()[pet].lower().replace(" ", "-") / "big.webp"
    strip.save(out, quality=88, alpha_quality=95, method=6)
    print(f"  large pictures: {strip.width}x{strip.height}, {out.stat().st_size // 1024} KB")


def contact(pets: list[int], out: Path, look: str) -> None:
    picks = [(0, FRONT, 0.0, 0)] + [(p, y, s * k, int(sh is None)) for p, y, _n, s, sh in list(CLIPS.values())[1:] for k in (0.2, 0.7)]
    jobs = [(pet, *p) for pet in pets for p in picks]
    sheet = render(jobs, 150, len(picks), look=look)
    page = Image.new("RGBA", sheet.size, (95, 127, 134, 255))
    page.alpha_composite(sheet)
    page.save(out)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("pets", type=int, nargs="+")
    a.add_argument("--look", type=Path)
    a.add_argument("--big", action="store_true", help="only the large pictures")
    a.add_argument("--toy", action="store_true", help="the Toy look, not the Drawn one")
    o = a.parse_args()
    style = "toy" if o.toy else "drawn"
    if o.look:
        contact(o.pets, o.look, style)
    else:
        for n in o.pets:
            if not o.big:
                bake(n, style)
            bake_big(n, style)
