"""Draws small test pets of our own, in every format people bring. No artist's files are used."""
import io
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw


def blob(size=(128, 128), feet=128, dx=0, squash=1.0, colour=(90, 160, 80, 255), eye=-14, back=(0, 0, 0, 0)) -> Image.Image:
    """A round green thing that looks left, unless eye says otherwise."""
    im = Image.new("RGBA", size, back)
    d, cx = ImageDraw.Draw(im), size[0] / 2 + dx
    k = size[1] / 128
    high, wide = 84 * squash * k, 70 / squash * k
    d.ellipse((cx - wide / 2, feet - high, cx + wide / 2, feet - 6 * k), fill=colour, outline=(30, 50, 30, 255), width=max(1, round(3 * k)))
    d.ellipse((cx + (eye - 5) * k, feet - high * .7, cx + (eye + 5) * k, feet - high * .7 + 12 * k), fill=(20, 20, 20, 255))
    for s in (-14, 14):
        d.rectangle((cx + s * k - 6 * k, feet - 9 * k, cx + s * k + 6 * k, feet - 1), fill=(200, 120, 60, 255))
    return im


def png(im: Image.Image, **more) -> bytes:
    out = io.BytesIO()
    im.save(out, **({"format": "PNG"} | more))
    return out.getvalue()


def shimeji_pictures() -> dict[str, bytes]:
    out = {}
    for n in range(1, 47):
        im = blob(dx={2: -4, 3: 4, 5: -8, 6: 8}.get(n, 0), squash={11: .75, 21: .5, 4: 1.1}.get(n, 1))
        if n in (12, 13, 14):                      # on a wall: hands reach the middle line at the left
            im = Image.new("RGBA", (128, 128))
            im.paste(blob((64, 128)), (62, 0))
        if n in (23, 24, 25):                      # from the ceiling: hands at 48
            im = Image.new("RGBA", (128, 128))
            ImageDraw.Draw(im).rectangle((58, 48, 70, 70), fill=(200, 120, 60, 255))
            im.alpha_composite(blob((128, 64), 64), (0, 62))
        out[f"shime{n}.png"] = png(im)
    return out


def pose(n: int, ticks: int, anchor="64,128", speed="0,0") -> str:
    return f'<Pose Image="/shime{n}.png" ImageAnchor="{anchor}" Velocity="{speed}" Duration="{ticks}" />'


ACTIONS = f"""<?xml version="1.0" encoding="UTF-8" ?>
<Mascot xmlns="http://www.group-finity.com/Mascot"><ActionList>
<Action Name="Falling" Type="Embedded" Class="com.group_finity.mascot.action.Fall" Gravity="2"><Animation>{pose(4, 250)}</Animation></Action>
<Action Name="Stand" Type="Stay" BorderType="Floor"><Animation>{pose(1, 250)}</Animation></Action>
<Action Name="Walk" Type="Move" BorderType="Floor"><Animation>{''.join(pose(n, 6, speed='-2,0') for n in (1, 2, 1, 3))}</Animation></Action>
<Action Name="Sit" Type="Stay" BorderType="Floor"><Animation>{pose(11, 250)}</Animation></Action>
<Action Name="Sprawl" Type="Stay" BorderType="Floor"><Animation>{pose(21, 250)}</Animation></Action>
<Action Name="GrabCeiling" Type="Stay" BorderType="Ceiling"><Animation>{pose(23, 250, '64,48')}</Animation></Action>
<Action Name="ClimbWall" Type="Move" BorderType="Wall">
<Animation Condition="#{{TargetY &lt; mascot.anchor.y}}">{''.join(pose(n, t) for n, t in ((14, 16), (12, 4), (13, 16)))}</Animation>
<Animation Condition="#{{java.lang.Runtime.getRuntime().exec('touch /tmp/never')}}">{pose(9, 9)}</Animation></Action>
<Action Name="Resisting" Type="Embedded"><Animation>{''.join(pose(n, t) for n, t in ((5, 5), (6, 5), (1, 50), (5, 5), (6, 5)))}</Animation></Action>
</ActionList><ActionList><Action Name="Fall" Type="Sequence" Loop="false"><ActionReference Name="Falling"/></Action></ActionList></Mascot>"""

JAPANESE = """<?xml version="1.0" encoding="UTF-8" ?><マスコット xmlns="http://www.group-finity.com/Mascot"><動作リスト>
<動作 名前="立つ" 種類="静止" 枠="地面"><アニメーション><ポーズ 画像="/shime1.png" 基準座標="64,128" 移動速度="0,0" 長さ="250" /></アニメーション></動作>
<動作 名前="歩く" 種類="移動" 枠="地面"><アニメーション><ポーズ 画像="/shime2.png" 基準座標="64,128" 移動速度="-2,0" 長さ="6" />
<ポーズ 画像="/shime3.png" 基準座標="64,128" 移動速度="-2,0" 長さ="9" /></アニメーション></動作></動作リスト></マスコット>"""


def pack(path: Path, files: dict[str, bytes | str], how=zipfile.ZIP_DEFLATED) -> Path:
    with zipfile.ZipFile(path, "w", how) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return path


def shimeji(path: Path, where="img/crazy_frog/", conf: dict[str, str] | None = None, without: tuple[int, ...] = ()) -> Path:
    pics = {where + k: v for k, v in shimeji_pictures().items() if k not in {f"shime{n}.png" for n in without}}
    return pack(path, pics | ({"conf/actions.xml": ACTIONS, "conf/behaviors.xml": "<Mascot/>"} if conf is None else conf))


def bouncing(n=8, size=(96, 96), back=(0, 0, 0, 0)) -> list[Image.Image]:
    return [blob(size, size[1] - (i % 4) * 4, eye=14, back=back) for i in range(n)]


def animation(path: Path, frames: list[Image.Image], ms=90) -> Path:
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=ms, loop=0, **({"disposal": 2} if path.suffix == ".gif" else {}))
    return path


def sheet(path: Path, cols=6, rows=3, cell=48, used=(6, 6, 4)) -> Path:
    im = Image.new("RGBA", (cols * cell, rows * cell))
    for r in range(rows):
        for c in range(used[r]):
            im.paste(blob((cell, cell), cell, dx=(c % 2) * 2, squash=(1, 1, .7)[r], eye=14), (c * cell, r * cell))
    im.save(path)
    return path
