"""Where a pet can stand, climb and hang. Everything is in screen points, with y growing downwards."""
from collections.abc import Iterable
from dataclasses import dataclass

HEADROOM = 90    # a window's top edge needs this much screen above it, or the pet would be cut off
SIDE_ROOM = 70   # and its side needs this much beside it
MIN_LEDGE, MIN_WALL = 60, 60
STEP_OVER = 20   # level edges this close make one path, such as a row of widgets


@dataclass(frozen=True)
class Rect:
    x: float
    y: float
    w: float
    h: float

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def bottom(self) -> float:
        return self.y + self.h

    def holds(self, x: float, y: float) -> bool:
        return self.x <= x <= self.right and self.y <= y <= self.bottom


@dataclass(frozen=True)
class Window:
    """Someone else's window. Only its place is known, never its name or what's in it."""
    id: int
    box: Rect


@dataclass(frozen=True)
class Ledge:
    """A flat edge to stand on. No window means the bottom of the screen."""
    x0: float
    x1: float
    y: float
    win: int | None = None


@dataclass(frozen=True)
class Wall:
    """Something to climb, with the pet on its left (side -1) or right (side 1): the side of a window that
    can be seen, or a side of the screen. Screens count down from -1, so they never clash with windows."""
    x: float
    y0: float
    y1: float
    side: int
    win: int


def cut(spans: list[tuple[float, float]], lo: float, hi: float) -> list[tuple[float, float]]:
    """Take lo to hi out of every span."""
    out = []
    for a, b in spans:
        if hi <= a or lo >= b:
            out.append((a, b))
            continue
        if lo > a:
            out.append((a, lo))
        if hi < b:
            out.append((hi, b))
    return out


class World:
    def __init__(self, screens: list[Rect], windows: Iterable[Window] = ()) -> None:
        """windows go from front to back."""
        self.screens, self.windows = screens, tuple(windows)
        self.ledges = [Ledge(s.x, s.right, s.bottom) for s in screens]
        self.walls: list[Wall] = []
        self.sides = [w for i, s in enumerate(screens) for w in self._screen_sides(-1 - i, s)]
        for i, w in enumerate(self.windows):
            self._add_edges(w, [f.box for f in self.windows[:i]])
        self._bridge()

    def _bridge(self) -> None:
        """Small gaps between level tops can be stepped over, unless something covers them."""
        tops = sorted((e for e in self.ledges if e.win is not None), key=lambda e: e.x0)
        for a in tops:
            for b in tops:
                if a.win != b.win and abs(a.y - b.y) < 1 and 1 < b.x0 - a.x1 <= STEP_OVER:
                    x = (a.x1 + b.x0) / 2
                    if not any(w.box.holds(x, a.y) for w in self.windows):
                        self.ledges.append(Ledge(a.x1, b.x0, a.y, a.win))

    def _screen_sides(self, win: int, s: Rect) -> list[Wall]:
        """Its left and right, except where another screen carries on."""
        out = []
        for side, x in ((1, s.x), (-1, s.right)):
            tall = [(s.y, s.bottom)]
            for o in self.screens:
                if o is not s and o.x - 1 <= x <= o.right + 1:
                    tall = cut(tall, o.y, o.bottom)
            out += [Wall(x, lo, hi, side, win) for lo, hi in tall if hi - lo >= MIN_WALL]
        return out

    def _add_edges(self, w: Window, front: list[Rect]) -> None:
        """Only the parts of a window that can be seen count."""
        b = w.box
        spans = [(b.x, b.right)]
        for f in front:
            if f.y <= b.y < f.bottom:
                spans = cut(spans, f.x, f.right)
        for s in self.screens:
            if not s.y + HEADROOM <= b.y <= s.bottom - 4:
                continue
            for lo, hi in spans:
                lo, hi = max(lo, s.x), min(hi, s.right)
                if hi - lo >= MIN_LEDGE:
                    self.ledges.append(Ledge(lo, hi, b.y, w.id))
        for side, x in ((-1, b.x), (1, b.right)):
            tall = [(b.y, b.bottom)]
            for f in front:
                if f.x <= x <= f.right:
                    tall = cut(tall, f.y, f.bottom)
            for lo, hi in tall:
                s = self.screen_at(x + side * SIDE_ROOM, (lo + hi) / 2)
                lo, hi = max(lo, s.y), min(hi, s.bottom)
                if s.x <= x + side * SIDE_ROOM <= s.right and hi - lo >= MIN_WALL:
                    self.walls.append(Wall(x, lo, hi, side, w.id))

    def screen_at(self, x: float, y: float) -> Rect:
        """The screen holding this point, or the nearest one."""
        def away(s: Rect) -> float:
            dx = max(s.x - x, 0, x - s.right)
            dy = max(s.y - y, 0, y - s.bottom)
            return dx * dx + dy * dy
        return min(self.screens, key=away)

    def span(self, x: float, y: float) -> tuple[float, float]:
        """How far left and right you can go at this height, across screens that touch."""
        here = self.screen_at(x, y)
        lo, hi = here.x, here.right
        grew = True
        while grew:
            grew = False
            for s in self.screens:
                if not s.y <= y <= s.bottom:
                    continue
                if s.x < lo <= s.right + 1:
                    lo, grew = s.x, True
                if s.x - 1 <= hi < s.right:
                    hi, grew = s.right, True
        return lo, hi

    def window(self, win: int | None) -> Rect | None:
        return next((w.box for w in self.windows if w.id == win), None)

    def landing(self, x: float, y0: float, y1: float) -> Ledge | None:
        """The first ledge crossed when falling from y0 to y1."""
        hit = [e for e in self.ledges if e.x0 <= x <= e.x1 and y0 <= e.y <= y1]
        return min(hit, key=lambda e: e.y) if hit else None

    def ledge_under(self, x: float, y: float, win: int | None = None) -> Ledge | None:
        """What is underfoot, preferring the window it already stands on."""
        under = [e for e in self.ledges if e.x0 <= x <= e.x1 and abs(e.y - y) < 1]
        return next((e for e in under if e.win == win), under[0] if under else None)

    def walkable(self, x: float, edge: Ledge) -> tuple[float, float]:
        """How far it can walk each way. Level edges that touch make one long path."""
        lo, hi = edge.x0, edge.x1
        grew = True
        while grew:
            grew = False
            for e in self.ledges:
                if abs(e.y - edge.y) < 1:
                    if e.x0 < lo <= e.x1 + 1:
                        lo, grew = e.x0, True
                    if e.x0 - 1 <= hi < e.x1:
                        hi, grew = e.x1, True
        left, right = self.span(x, edge.y)
        return max(lo, left), min(hi, right)

    def wall(self, win: int | None, side: int, y: float) -> Wall | None:
        """The side of this window or screen, if it can be climbed at this height."""
        return next((w for w in (*self.walls, *self.sides) if w.win == win and w.side == side and w.y0 - 1 <= y <= w.y1 + 1), None)

    def corner(self, win: int, side: int) -> Ledge | None:
        """The top edge beside this corner, if the corner itself can be seen."""
        box = self.window(win)
        if box is None:
            return None
        x = box.x if side < 0 else box.right
        return next((e for e in self.ledges if e.win == win and abs((e.x0 if side < 0 else e.x1) - x) < 1), None)

    def bottom_seen(self, win: int, x: float) -> float | None:
        """Height of this window's bottom edge, if it can be seen here."""
        for i, w in enumerate(self.windows):
            if w.id == win:
                y = w.box.bottom
                hidden = any(f.box.holds(x, y) for f in self.windows[:i])
                on_screen = any(s.holds(x, y) for s in self.screens)
                return y if w.box.x <= x <= w.box.right and on_screen and not hidden else None
        return None
