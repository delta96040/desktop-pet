"""Samples of three looks for the same pets, side by side and walking: design/previews/looks.png and looks.gif."""
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bake

CAST = ("Slime", "Shiba", "Ninja apprentice", "Star witch", "Gizmo hedgehog", "Tiny knight")
INK = (35, 28, 40)
JS = (bake.ROOT / "art/pets3d.js").read_text()
# flat paint: one shadow colour with a hard edge, no shine, no soft light
FLAT = [("smoothstep(.36,.66,df*mix(.72,1.,sh))", "smoothstep(.455,.475,df*mix(.8,1.,sh))"),
        ("vec3(.50,.43,.60),vec3(1.04,1.,.95)", "vec3(.70,.62,.80),vec3(1.06,1.04,1.)"),
        ("mix(.62,1.,ao)", "mix(.93,1.,ao)"), ("o+=c*pow(f,2.5)*.35*max(n.y+.3,0.)", "o+=0."), ("o+=sp*.16", "o+=0."),
        ("o+=smoothstep(.25,.9,sp)*.55", "o+=smoothstep(.80,.84,sp)*.7"),
        ("smoothstep(.80,.93,f)", "smoothstep(.86,.90,f)")]


def render(js: str, jobs):
    class Text:                                     # bake.render reads the drawing code from its own file
        def __truediv__(self, name): return Text() if name == "art/pets3d.js" else None
        def read_text(self): return js
    root, bake.ROOT = bake.ROOT, Text()
    try:
        return bake.render(jobs, 330, 12)
    finally:
        bake.ROOT = root


def outline(im, wide: int, colour=INK):
    solid = im.getchannel("A").point(lambda a: 255 * (a > 100))
    ring = im.getchannel("A").filter(ImageFilter.MaxFilter(2 * wide + 1)).filter(ImageFilter.GaussianBlur(0.7))
    out = Image.new("RGBA", im.size, (*colour, 0))
    out.putalpha(ImageChops.lighter(ring, solid))
    out.alpha_composite(im)
    return out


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
    drawn = JS
    for a, b in FLAT:
        assert drawn.count(a) == 1, a
        drawn = drawn.replace(a, b)
    cut = lambda g, i: g.crop((i % 12 * 330, i // 12 * 330, i % 12 * 330 + 330, i // 12 * 330 + 330))
    toy, flat = ([cut(g, i) for i in range(len(jobs))] for g in (render(JS, jobs), render(drawn, jobs)))
    looks = [("1  Toy: what you have now", toy), ("2  Drawn: ink outline, flat colour", [outline(c, 3) for c in flat]),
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
