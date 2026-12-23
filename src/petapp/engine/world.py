"""Where a pet can stand. Everything is in screen points, with y growing downwards."""
from dataclasses import dataclass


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
class Ledge:
    """A flat edge to stand on."""
    x0: float
    x1: float
    y: float


class World:
    def __init__(self, screens: list[Rect]) -> None:
        self.screens = screens
        self.ledges = [Ledge(s.x, s.right, s.bottom) for s in screens]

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

    def landing(self, x: float, y0: float, y1: float) -> Ledge | None:
        """The first ledge crossed when falling from y0 to y1."""
        hit = [e for e in self.ledges if e.x0 <= x <= e.x1 and y0 <= e.y <= y1]
        return min(hit, key=lambda e: e.y) if hit else None

    def ledge_under(self, x: float, y: float) -> Ledge | None:
        return next((e for e in self.ledges if e.x0 <= x <= e.x1 and abs(e.y - y) < 1), None)
