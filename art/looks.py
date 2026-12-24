"""Samples of three looks for the same pets, side by side and walking: design/previews/looks.png and looks.gif."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bake

CAST = ("Slime", "Shiba", "Ninja apprentice", "Star witch", "Gizmo hedgehog", "Tiny knight")
INK = bake.INK

def pixel(im, tall: int = 82, colours: int = 20):
    small = im.resize((tall, tall), Image.Resampling.BOX)
    hard = small.getchannel("A").point(lambda a: 255 * (a > 120))
    flat = small.convert("RGB").quantize(colours, dither=Image.Dither.NONE).convert("RGBA")
    flat.putalpha(hard)
    ring = Image.new("RGBA", flat.size, (*INK, 0))
    ring.putalpha(hard.filter(ImageFilter.MaxFilter(3)))
    ring.alpha_composite(flat)
    return ring.resize((tall * 4, tall * 4), Image.Resampling.NEAREST)


def main() -> None:
    names, walk = bake.names(), bake.CLIPS["walk"]
    jobs = [(names.index(n), walk[0], bake.SIDE - .35, i * walk[3] / 12, 0) for n in CAST for i in range(12)]
    jobs += [(names.index(n), 0, bake.FRONT, 0.6, 0) for n in CAST]
    cut = lambda g, i: g.crop((i % 12 * 330, i // 12 * 330, i % 12 * 330 + 330, i // 12 * 330 + 330))
    toy, flat = ([cut(g, i) for i in range(len(jobs))] for g in (bake.render(jobs, 330, 12, look=k) for k in ("toy", "drawn")))
    looks = [("1  Toy: what you have now", toy), ("2  Drawn: ink outline, flat colour", [bake.outline(c, 3) for c in flat]),
             ("3  Pixel: like an old game", [pixel(c) for c in flat])]
    font = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", 22)
    # drawn and pixel pets step fewer times a second, as drawn animation does
    step = [lambda i: i, lambda i: i // 2 * 2, lambda i: i // 3 * 3]

    def page(pick, cell=200):
        o = Image.new("RGB", (cell * len(CAST) + 40, 3 * (cell + 50) + 20), (226, 230, 234))
        d = ImageDraw.Draw(o)
        for row, (title, pics) in enumerate(looks):
            y = row * (cell + 50) + 14
            d.text((24, y), title, INK, font)
            for k in range(len(CAST)):
                im = pics[pick(k, row)]
                way = Image.Resampling.NEAREST if row == 2 else Image.Resampling.LANCZOS
                im = im.resize((cell, cell) if row < 2 else (164, 164), way)
                o.paste(im, (20 + k * cell + (cell - im.width) // 2, y + 34 + (cell - im.height) // 2), im)
        return o

    out = bake.ROOT / "design/previews"
    page(lambda k, row: 72 + k).save(out / "looks.png")
    frames = [page(lambda k, row: k * 12 + step[row](i)) for i in range(12)]
    first = frames[0].quantize(255, dither=Image.Dither.NONE)
    frames = [f.quantize(palette=first, dither=Image.Dither.NONE) for f in frames]
    frames[0].save(out / "looks.gif", save_all=True, append_images=frames[1:], duration=80, loop=0)


if __name__ == "__main__":
    main()
