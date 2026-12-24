"""Weight and movement: standing, falling, being held and being thrown."""
from collections import deque

from petapp.engine.world import Ledge, World

GRAVITY = 2400.0      # points per second, per second
TOP_SPEED = 2600.0
BOUNCE = 0.35         # speed kept after hitting the side of the screen
SOFT, SKID = 260.0, 0.15


class Body:
    def __init__(self, x: float, y: float, half: float) -> None:
        self.x, self.y, self.half = x, y, half  # middle of the feet, and half the pet's width
        self.vx = self.vy = 0.0
        self.state = "air"       # air, held, ground, wall, hop or hang
        self.host: int | None = None               # the window it is on, if any
        self.bumped = 0          # just flew into the left (1) or right (-1) side of the screen
        self.trail: deque[tuple[float, float, float]] = deque(maxlen=12)

    def grab(self, now: float) -> None:
        self.state, self.vx, self.vy, self.host = "held", 0.0, 0.0, None
        self.trail.clear()
        self.trail.append((now, self.x, self.y))

    def drag(self, x: float, y: float, now: float) -> None:
        self.x, self.y = x, y
        self.trail.append((now, x, y))

    def pull(self, now: float) -> tuple[float, float]:
        """Speed over the last tenth of a second."""
        recent = [p for p in self.trail if now - p[0] <= 0.1]
        if len(recent) < 2 or recent[-1][0] - recent[0][0] < 0.004:
            return 0.0, 0.0
        (t0, x0, y0), (t1, x1, y1) = recent[0], recent[-1]
        fast = lambda v: max(-TOP_SPEED, min(TOP_SPEED, v))
        return fast((x1 - x0) / (t1 - t0)), fast((y1 - y0) / (t1 - t0))

    def release(self, now: float) -> None:
        self.vx, self.vy = self.pull(now)
        self.state = "air"

    def fall(self, vx: float = 0.0, vy: float = 0.0) -> None:
        self.state, self.vx, self.vy, self.host = "air", vx, vy, None

    def stand(self, edge: Ledge) -> None:
        self.state, self.vx, self.vy, self.y, self.host = "ground", 0.0, 0.0, edge.y, edge.win

    def step(self, dt: float, world: World) -> float:
        """Move through the air. Returns the landing speed, or 0 if still flying."""
        self.bumped = 0
        if self.state != "air":
            return 0.0
        if not any(s.holds(self.x, self.y) for s in world.screens):
            s = world.screen_at(self.x, self.y)       # thrown over the top, or a screen was unplugged
            self.x = min(max(self.x, s.x + self.half), s.right - self.half)
            self.y = min(max(self.y, s.y - s.h / 2), s.bottom)   # never gone for more than a moment
        self.vy = min(TOP_SPEED, self.vy + GRAVITY * dt)
        lo, hi = world.span(self.x, max(self.y, world.screen_at(self.x, self.y).y))
        self.x += self.vx * dt
        if self.x < lo + self.half:
            self.x, self.vx, self.bumped = lo + self.half, abs(self.vx) * BOUNCE, 1
        elif self.x > hi - self.half:
            self.x, self.vx, self.bumped = hi - self.half, -abs(self.vx) * BOUNCE, -1
        y0, self.y = self.y, self.y + self.vy * dt
        if self.vy > 0 and (edge := world.landing(self.x, y0 - 0.5, self.y)):
            speed = self.vy
            self.stand(edge)
            return speed
        return 0.0
