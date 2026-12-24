"""Makes everything in site/public/assets from the app's own pets, and puts the app's version in the page. Needs Google Chrome.

  .venv/bin/python site/make_assets.py            all of it
  .venv/bin/python site/make_assets.py --quick    all but the cat's large pictures and the share picture
"""
import json
import math
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "art"), str(ROOT / "src")]
import bake  # noqa: E402
from petapp import __version__  # noqa: E402
from petapp.pets.labels import INK, look  # noqa: E402

PETS, OUT = ROOT / "src/petapp/resources/pets", ROOT / "site/public/assets"
LIVE = ("idle", "walk", "happy", "sit", "held", "fall", "climb", "hang")      # what a pet does on the page
STORY = ("idle", "walk", "happy", "sit", "fall", "climb", "hang")             # what the cat does in the story
COLS, SHARPER = 12, 1.75                                                      # the story's cat is this much larger
STILL_W, STILL_H, ACROSS = 272, 240, 6                                        # one still on a box


def save(im: Image.Image, path: Path, quality: int = 84) -> None:
    im.save(path, quality=quality, alpha_quality=90, method=6)
    print(f"{path.relative_to(OUT)}: {im.width}x{im.height}, {path.stat().st_size // 1024} KB")


def shorten(sheet: Image.Image, j: dict, keep: tuple[str, ...]) -> tuple[Image.Image, dict]:
    """The same sheet with only these clips."""
    (w, h), cols = j["cell"], j["columns"]
    n, clips, cells = 0, {}, []
    for name in keep:
        c = j["clips"][name]
        for i in range(c["first"], c["first"] + len(c["ms"])):
            x, y = i % cols * w, i // cols * h
            cells.append(sheet.crop((x, y, x + w, y + h)))
        clips[name] = {**c, "first": n}
        n += len(c["ms"])
    out = Image.new("RGBA", (w * COLS, h * math.ceil(n / COLS)))
    for i, c in enumerate(cells):
        out.paste(c, (i % COLS * w, i // COLS * h))
    return out, clips


def pet(d: Path) -> dict:
    j = json.loads((d / "pet.json").read_text())
    sheet, clips = shorten(Image.open(d / "sheet.webp").convert("RGBA"), j, LIVE)
    sheet.save(OUT / "pets" / f"{d.name}.webp", quality=80, alpha_quality=88, method=6)
    ink, shape = look(j["number"], "", "")
    return {"id": d.name, "name": j["name"], "n": j["number"], "ink": INK[ink], "shape": shape, "cell": j["cell"], "clips": clips}


def pets() -> list[dict]:
    (OUT / "pets").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:                  # saving is slow, and each pet stands alone
        made = sorted(pool.map(pet, sorted(PETS.iterdir())), key=lambda p: p["n"])
    kb = sum(f.stat().st_size for f in (OUT / "pets").iterdir()) // 1024
    print(f"{len(made)} pets, {kb} KB together, each loaded only when it comes out")
    return made


def stills(made: list[dict]) -> None:
    sheet = Image.new("RGBA", (STILL_W * ACROSS, STILL_H * math.ceil(len(made) / ACROSS)))
    for i, p in enumerate(made):
        strip = Image.open(PETS / p["id"] / "big.webp").convert("RGBA")
        one = strip.crop((0, 0, strip.width // 4, strip.height))
        k = min(STILL_W / one.width, STILL_H / one.height)
        one = one.resize((round(one.width * k), round(one.height * k)), Image.Resampling.LANCZOS)
        sheet.paste(one, (i % ACROSS * STILL_W + (STILL_W - one.width) // 2, i // ACROSS * STILL_H + STILL_H - one.height))
    save(sheet, OUT / "stills.webp")


def looks() -> None:
    """The same pet in both looks."""
    for name, folder in (("drawn", "pets"), ("toy", "toys")):
        strip = Image.open(PETS.parent / folder / "shiba/big.webp").convert("RGBA")
        one = strip.crop((0, 0, strip.width // 4, strip.height))
        k = min(371 / one.width, 529 / one.height)
        one = one.resize((round(one.width * k), round(one.height * k)), Image.Resampling.LANCZOS)
        im = Image.new("RGBA", (371, 529))
        im.paste(one, ((371 - one.width) // 2, 529 - one.height))
        save(im, OUT / f"look-{name}.webp")


def cat() -> dict:
    """The tabby again, drawn larger for the story, so it's sharp on a Retina screen."""
    thin = bake.outline
    bake.outline = lambda im, wide: thin(im, round(wide * SHARPER))
    bake.SIZE, bake.UNIT = round(bake.SIZE * SHARPER), bake.UNIT * SHARPER
    bake.CLIPS = {k: v for k, v in bake.CLIPS.items() if k in STORY}
    with tempfile.TemporaryDirectory() as tmp:
        bake.PLACES = {"drawn": Path(tmp)}
        bake.bake(2, "drawn")
        j = json.loads((Path(tmp) / "tabby/pet.json").read_text())
        save(Image.open(Path(tmp) / "tabby/sheet.webp").convert("RGBA"), OUT / "cat.webp")
        bake.BIG = {"idle": bake.BIG["idle"], "happy": bake.BIG["happy"]}
        bake.BIG_SIZE = 1300
        bake.bake_big(2, "drawn")
        save(Image.open(Path(tmp) / "tabby/big.webp").convert("RGBA"), OUT / "cat-in-box.webp")
    return {"id": "cat", "cell": j["cell"], "clips": j["clips"], "sharper": SHARPER}


def share() -> None:
    """The picture that messaging apps show beside a link."""
    with tempfile.TemporaryDirectory() as tmp:
        shot = Path(tmp) / "s.png"
        subprocess.run([bake.CHROME, "--headless=new", "--hide-scrollbars", "--allow-file-access-from-files", f"--user-data-dir={tmp}/profile",
                        "--window-size=1200,630", "--virtual-time-budget=4000", f"--screenshot={shot}",
                        (ROOT / "site/public/index.html").as_uri() + "?share"], check=True, timeout=55, capture_output=True)
        Image.open(shot).convert("RGB").save(OUT / "share.jpg", quality=86)
    print(f"share.jpg: {(OUT / 'share.jpg').stat().st_size // 1024} KB")


if __name__ == "__main__":
    data, page = ROOT / "site/public/pets.js", ROOT / "site/public/index.html"
    made = pets()
    stills(made)
    looks()
    if "--quick" in sys.argv:
        story = json.loads(re.search(r"const CAT=(.*);", data.read_text())[1])
    else:
        story = cat()
    data.write_text("// Made by site/make_assets.py from the app's own pets\nconst PETS=" + json.dumps(made, separators=(",", ":"))
                    + ";\nconst CAT=" + json.dumps(story, separators=(",", ":")) + ";\n")
    icon = Image.open(ROOT / "src/petapp/resources/icon.png")
    for s in (64, 180):
        icon.resize((s, s), Image.Resampling.LANCZOS).save(OUT / f"icon-{s}.png")
    if page.exists():
        page.write_text(re.sub(r"AnyPets-\d+\.\d+\.\d+", f"AnyPets-{__version__}", re.sub(r"download/v\d+\.\d+\.\d+", f"download/v{__version__}", page.read_text())))
        if "--quick" not in sys.argv:
            share()
