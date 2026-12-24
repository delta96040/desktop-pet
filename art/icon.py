"""Draws the app icon: the tabby on a matchbox label. Makes packaging/AnyPets.icns and AnyPets.ico."""
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bake import BIG, ROOT, render

INK, GOLD, RED, CREAM, STRIKE = "#23202B", "#E9B93F", "#CF3A2B", "#FBF1DC", "#4D3530"
N = 2048                                                       # drawn large, then made smaller


def label(small: bool) -> Image.Image:
    """824 of 1024 wide, as Mac icons are. Small sizes lose the inner line and get a bigger head."""
    out, k = Image.new("RGBA", (N, N)), N / 1024
    box = [100 * k, 100 * k, 924 * k, 924 * k]
    mask = Image.new("L", (N, N))
    ImageDraw.Draw(mask).rounded_rectangle(box, 180 * k, fill=255)
    face = Image.new("RGBA", (N, N), GOLD)
    d = ImageDraw.Draw(face)
    d.ellipse([212 * k, 170 * k, 812 * k, 770 * k], fill=RED)
    cat = render([(2, *BIG["idle"])], 1400, 1)
    cat = cat.crop(cat.getchannel("A").point(lambda a: 255 * (a > 8)).getbbox())
    wide = round((640 if small else 560) * k)
    cat = cat.resize((wide, round(cat.height * wide / cat.width)), Image.Resampling.LANCZOS)
    face.alpha_composite(cat, (round(530 * k - wide / 2), round((170 if small else 205) * k)))
    d.rectangle([0, 806 * k, N, N], fill=STRIKE)
    d.rectangle([0, 794 * k, N, 808 * k], fill=INK)
    out.paste(face, (0, 0), mask)
    ImageDraw.Draw(out).rounded_rectangle(box, 180 * k, outline=INK, width=round((26 if small else 16) * k))
    return out


def main() -> None:
    big, small = label(False), label(True)
    big.resize((1024, 1024), Image.Resampling.LANCZOS).save(ROOT / "packaging/icon.png")
    big.resize((256, 256), Image.Resampling.LANCZOS).save(ROOT / "src/petapp/resources/icon.png")
    size = lambda n: (small if n <= 64 else big).resize((n, n), Image.Resampling.LANCZOS)
    with tempfile.TemporaryDirectory() as tmp:
        place = Path(tmp) / "a.iconset"
        place.mkdir()
        for n in (16, 32, 128, 256, 512):
            size(n).save(place / f"icon_{n}x{n}.png")
            size(2 * n).save(place / f"icon_{n}x{n}@2x.png")
        subprocess.run(["iconutil", "-c", "icns", place, "-o", ROOT / "packaging/AnyPets.icns"], check=True)
    # Windows icons fill their square
    trim = lambda im, n: im.crop((200, 200, 1848, 1848)).resize((n, n), Image.Resampling.LANCZOS)
    pics = [trim(small if n <= 64 else big, n) for n in (256, 128, 64, 48, 32, 24, 16)]
    pics[0].save(ROOT / "packaging/AnyPets.ico", append_images=pics[1:], sizes=[p.size for p in pics])


if __name__ == "__main__":
    main()
