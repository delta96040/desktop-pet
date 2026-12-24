"""Pictures in, frames out. Also removes plain backgrounds and finds the grid of a sprite sheet."""
import io
import struct
from dataclasses import dataclass, replace

from PIL import Image, ImageChops, ImageDraw, UnidentifiedImageError

from petapp.importing.source import Problem, incomplete, too_big

KINDS = ("PNG", "GIF", "WEBP", "JPEG", "BMP")      # the only readers a stranger's file may reach
ENDINGS = (".png", ".apng", ".gif", ".webp", ".jpg", ".jpeg", ".bmp")
MOST_PIXELS = 40_000_000       # in one picture
MOST_FRAMES = 600
ALL_PIXELS = 700_000_000       # in all the frames of one animation, together
KEPT = 512                     # longest side of a frame we hold on to
Image.MAX_IMAGE_PIXELS = MOST_PIXELS


@dataclass(frozen=True)
class Frame:
    image: Image.Image                          # RGBA
    ms: int = 200
    anchor: tuple[float, float] | None = None   # where it touches the ground, wall or ceiling

    def scaled(self, k: float) -> "Frame":
        if k == 1:
            return self
        w, h = (max(1, round(v * k)) for v in self.image.size)
        how = Image.Resampling.NEAREST if k > 1 and float(k).is_integer() else Image.Resampling.LANCZOS
        return replace(self, image=self.image.resize((w, h), how),
                       anchor=self.anchor and (self.anchor[0] * k, self.anchor[1] * k))


def visible(image: Image.Image) -> tuple[int, int, int, int] | None:
    return image.getchannel("A").point(lambda a: 255 * (a > 8)).getbbox()


def read_frames(data: bytes, name: str, whole: bool = False) -> list[Frame]:
    """Every frame of a picture or animation. whole keeps full size, for sprite sheets."""
    try:
        with Image.open(io.BytesIO(data), formats=KINDS) as im:
            n = getattr(im, "n_frames", 1)
            size = im.width * im.height
            if size > MOST_PIXELS or n > MOST_FRAMES or size * n > ALL_PIXELS:
                raise too_big(name)
            out = []
            for i in range(n):
                im.seek(i)
                im.load()                          # WebP only knows a frame's time after this
                ms = im.info.get("duration", 0)
                f = Frame(im.convert("RGBA"), int(ms) if ms and 20 <= ms <= 60_000 else 100)
                out.append(f if whole and n == 1 else f.scaled(min(1, KEPT / max(im.size))))
            return out
    except (Image.DecompressionBombError, Image.DecompressionBombWarning, MemoryError) as e:
        raise too_big(name) from e
    except UnidentifiedImageError as e:
        if data[:4] in (b"\x89PNG", b"GIF8", b"RIFF"):
            raise incomplete(name) from e
        raise Problem(f"{name} isn't a picture this app can read", "Use a PNG, GIF, APNG, WebP or JPEG, or a Shimeji pack.") from e
    except (OSError, EOFError, SyntaxError, ValueError, IndexError, KeyError, TypeError, struct.error, OverflowError) as e:
        raise incomplete(name) from e


def erase_background(image: Image.Image) -> Image.Image:
    """Clears a plain background. Leaves the picture alone if it already has gaps, or if the edge isn't one colour."""
    if image.getchannel("A").getextrema()[0] < 250:
        return image
    w, h = image.size
    if min(w, h) < 4:
        return image
    rgb = image.convert("RGB")
    edge = Image.new("RGB", (2 * w + 2 * h, 1))
    edge.paste(rgb.crop((0, 0, w, 1)), (0, 0))
    edge.paste(rgb.crop((0, h - 1, w, h)), (w, 0))
    edge.paste(rgb.crop((0, 0, 1, h)).transpose(Image.Transpose.ROTATE_90), (2 * w, 0))
    edge.paste(rgb.crop((w - 1, 0, w, h)).transpose(Image.Transpose.ROTATE_90), (2 * w + h, 0))
    middle = tuple(sorted(edge.getchannel(c).tobytes())[edge.width // 2] for c in range(3))
    far = lambda im: _furthest(ImageChops.difference(im, Image.new("RGB", im.size, middle)))
    if sum(v < 28 for v in far(edge).tobytes()) < 0.9 * edge.width:
        return image
    # 0 where it looks like background. Fill inwards from outside, so the same colour inside a pet stays.
    room = Image.new("L", (w + 2, h + 2), 0)
    room.paste(far(rgb).point(lambda v: 255 * (v >= 28)), (1, 1))
    ImageDraw.floodfill(room, (0, 0), 128)
    outside = room.crop((1, 1, w + 1, h + 1)).point(lambda v: 255 * (v == 128))
    clear = image.copy()
    clear.putalpha(ImageChops.invert(outside))
    return clear if visible(clear) else image


def _furthest(diff: Image.Image) -> Image.Image:
    r, g, b = diff.split()
    return ImageChops.lighter(ImageChops.lighter(r, g), b)


# sprite sheets
def _runs(used: list[bool]) -> int:
    return sum(1 for i, u in enumerate(used) if u and not (i and used[i - 1]))


def _split(used: list[bool]) -> int:
    """How many equal parts, judging by the empty lines between them."""
    size, runs = len(used), _runs(used)
    fits = [n for n in range(1, 41) if size % n == 0 and size // n >= 8
            and all(not (used[k * size // n - 1] and used[k * size // n]) for k in range(1, n))
            and all(any(used[k * size // n:(k + 1) * size // n]) for k in range(n))]
    return runs if runs in fits else max((n for n in fits if n <= runs), default=1)


def suggest_grid(sheet: Image.Image) -> tuple[int, int]:
    """Columns and rows. (1, 1) means it looks like one picture."""
    solid = sheet.getchannel("A").point(lambda a: 255 * (a > 8))
    if not solid.getbbox():
        return 1, 1
    across = [v > 0 for v in _squash(solid, (sheet.width, 1))]
    rows = _split([v > 0 for v in _squash(solid, (1, sheet.height))])
    cols = _split(across)
    if cols == 1 and rows == 1 and sheet.width >= 2 * sheet.height and sheet.width % sheet.height == 0:
        cols = sheet.width // sheet.height            # a strip of squares with no gaps between
    return cols, rows


def _squash(solid: Image.Image, size: tuple[int, int]) -> list[int]:
    """Whether each column or row holds anything, found by the strongest pixel in it."""
    w, h = solid.size
    data = solid.tobytes()
    if size[1] == 1:
        total = 0
        for y in range(h):                          # a whole row at a time, as one big number
            total |= int.from_bytes(data[y * w:(y + 1) * w], "big")
        return list(total.to_bytes(w, "big"))
    empty = bytes(w)
    return [int(data[y * w:(y + 1) * w] != empty) for y in range(h)]


def cut(sheet: Image.Image, cols: int, rows: int, ms: int = 120) -> list[list[Frame]]:
    """One list of frames for every row, without the empty cells at its end."""
    cols, rows = max(1, min(40, cols, sheet.width)), max(1, min(40, rows, sheet.height))
    w, h = sheet.width // cols, sheet.height // rows
    out = []
    for r in range(rows):
        line = [sheet.crop((c * w, r * h, (c + 1) * w, (r + 1) * h)) for c in range(cols)]
        while line and not visible(line[-1]):
            line.pop()
        if not line:
            continue
        low = max(b[3] for im in line if (b := visible(im)))      # feet, not the bottom of the cell
        stand = (w / 2, low) if cols > 1 else None
        out.append([Frame(im, ms, stand).scaled(min(1, KEPT / max(im.size))) for im in line])
    return out
