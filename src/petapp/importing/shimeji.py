"""Shimeji packs: pictures called shime1.png, shime2.png..., and an actions.xml that says how to play them."""
import re
from collections import Counter
from pathlib import PurePosixPath
from xml.parsers import expat

from petapp.importing.pictures import Frame, read_frames, visible
from petapp.importing.source import Problem, Source

TICK = 40                      # milliseconds
MOST_POSES = 24                # in one move
PICTURE = re.compile(r"shime0*(\d+)\.png$", re.I)

# What each of our moves is called in a pack. The Japanese names are from the original program.
NAMES = {"idle": ("Stand", "立つ"), "walk": ("Walk", "歩く"), "sit": ("Sit", "座る"), "sleep": ("Sprawl", "寝そべる"),
         "held": ("Resisting", "Pinched", "抵抗する", "つままれる"), "fall": ("Falling", "落下する"), "climb": ("ClimbWall", "壁を登る"),
         "hang": ("GrabCeiling", "天井に掴まる")}

# The standard settings: picture number and ticks. Most packs change only the pictures.
FEET, CEILING = (64, 128), (64, 48)
USUAL = {"idle": ((1, 250),), "walk": ((1, 6), (2, 6), (1, 6), (3, 6)), "sit": ((11, 250),), "sleep": ((21, 250),),
         "held": ((5, 5), (6, 5)), "fall": ((4, 250),),
         "climb": ((14, 16), (14, 4), (12, 4), (13, 4), (13, 16), (13, 4), (12, 4), (14, 4)), "hang": ((23, 250),)}

Pose = tuple[str, tuple[float, float], int]        # picture, anchor, ticks


def read_actions(data: bytes) -> dict[str, list[Pose]]:
    """The first animation of every action. Conditions are formulas, which are never worked out or run."""
    actions: dict[str, list[list[Pose]]] = {}
    inside: list[str] = []

    def number(text: str, usual: float) -> float:
        try:
            return max(-4096.0, min(4096.0, float(text)))
        except ValueError:
            return usual

    def start(tag: str, a: dict[str, str]) -> None:
        if tag in ("Action", "動作"):
            inside.append(a.get("Name") or a.get("名前") or "")
        elif tag in ("Animation", "アニメーション") and inside:
            actions.setdefault(inside[-1], []).append([])
        elif tag in ("Pose", "ポーズ") and inside and actions.get(inside[-1]):
            image = (a.get("Image") or a.get("画像") or "").replace("\\", "/").lstrip("/")
            x, _, y = (a.get("ImageAnchor") or a.get("基準座標") or "").partition(",")
            ticks = number(a.get("Duration") or a.get("長さ") or "", 5)
            if image and len(actions[inside[-1]][-1]) < 200:
                actions[inside[-1]][-1].append((image, (number(x, 64), number(y, 128)), int(max(1, min(250, ticks)))))

    def end(tag: str) -> None:
        if tag in ("Action", "動作") and inside:
            inside.pop()

    def refuse(*_) -> None:
        raise ValueError("a pack has no reason to declare a document type")

    p = expat.ParserCreate()
    p.StartElementHandler, p.EndElementHandler, p.StartDoctypeDeclHandler = start, end, refuse
    p.Parse(data, True)
    return {name: next((a for a in found if a), []) for name, found in actions.items()}


def sets(source: Source) -> dict[str, dict[str, str]]:
    """Folder of each character, with its pictures: {folder: {small name: name in the source}}."""
    found: dict[str, dict[str, str]] = {}
    for name in source:
        path = PurePosixPath(name)
        if path.suffix.lower() == ".png" and "unused" not in (x.lower() for x in path.parts[:-1]):
            found.setdefault(str(path.parent), {})[path.name.lower()] = name
    return {f: pics for f, pics in found.items() if any(PICTURE.search(p) for p in pics)}


def settings_for(folder: str, source: Source) -> dict[str, list[Pose]]:
    """The character's own actions file, or the one for the whole pack."""
    who = PurePosixPath(folder)
    files = [n for n in source if n.lower().endswith(".xml")]

    def nearness(n: str) -> tuple[int, str]:
        parts = PurePosixPath(n).parts
        own = parts[:len(who.parts)] == who.parts if folder != "." else False
        return (0 if own else 1 if who.name in parts else 2, n)

    for n in sorted(files, key=nearness):
        parts = PurePosixPath(n).parts
        if nearness(n)[0] == 2 and len(parts) > 1 and parts[-2].lower() != "conf":
            continue                                # belongs to another character
        try:
            actions = read_actions(source.read(n))
        except (expat.ExpatError, ValueError, LookupError):
            continue
        if any(actions.get(x) for x in NAMES["idle"]):
            return actions
    return {}


def read_set(folder: str, pics: dict[str, str], source: Source) -> tuple[dict[str, list[Frame]], int]:
    """The moves of one character, and how many pictures its settings name that aren't there."""
    actions, cache, missing = settings_for(folder, source), {}, set()

    def numbered(n: int) -> str:
        return next((p for p in pics if (m := PICTURE.search(p)) and int(m[1]) == n), "")

    def frame(small: str, anchor: tuple[float, float], ticks: int, ceiling: bool) -> Frame | None:
        if small not in pics:
            return None
        if small not in cache:
            got = read_frames(source.read(pics[small]), PurePosixPath(small).name)[0].image
            cache[small] = got if visible(got) else None
        if not (im := cache[small]):
            return None
        _, top, _, low = visible(im)
        give = (low - top) * 0.35                   # settings may be nonsense, so stay near the feet or the hands
        near = top if ceiling else low
        x, y = min(max(anchor[0], 0), im.width), min(max(anchor[1], near - give), near + give)
        return Frame(im, ticks * TICK, (x, y))

    moves = {}
    for move, names in NAMES.items():
        poses: list[Pose] = next((actions[n] for n in names if actions.get(n)), [])
        if move == "held" and poses:
            poses = [p for p in poses if p[2] <= 5][:8] or poses       # the wriggling, without the long waits
        made = [frame(PurePosixPath(i).name.lower(), a, t, move == "hang") for i, a, t in poses[:MOST_POSES]]
        missing |= {i.lower() for (i, _, _), f in zip(poses, made) if f is None}
        if not any(made):
            usual = USUAL[move]
            made = [frame(numbered(n), CEILING if move == "hang" else FEET, t, move == "hang") for n, t in usual]
        if frames := [f for f in made if f]:
            moves[move] = frames
    if "idle" not in moves:
        first = min(pics, key=lambda p: int(m[1]) if (m := PICTURE.search(p)) else 10_000)
        if not (f := frame(first, FEET, 250, False)):
            raise Problem(f"{source.title} has empty pictures", "Its first picture shows nothing. Try the original download.")
        moves["idle"] = [f]
    return moves, len(missing)


def tidy_name(folder: str, source: Source, many: bool) -> str:
    name = PurePosixPath(folder).name
    dull = Counter(("", ".", "img", "image", "images", "shimeji", "shimeji-ee"))
    return name if name.lower() not in dull or many and name else PurePosixPath(source.title).stem
