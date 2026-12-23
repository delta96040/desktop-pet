"""One living pet: body, brain and clips together. No screen code here."""
import math
import random

from petapp.engine.body import SOFT, Body
from petapp.engine.brain import WALK, Brain
from petapp.engine.clips import Clip, Player
from petapp.engine.world import World

SQUASH = 0.22  # seconds


class Pet:
    def __init__(self, clips: dict[str, Clip], world: World, x: float, y: float, half: float,
                 level: str = "Calm", rng: random.Random | None = None) -> None:
        self.world, self.body = world, Body(x, y, half)
        self.brain, self.player = Brain(level, rng), Player(clips)
        self.flip, self.calm_motion = False, False
        self.swing = self.spin = 0.0              # held: angle in degrees, and how fast it changes
        self.squash, self.weight = 0.0, 0.0       # landing: seconds left, and how hard
        self.player.play("fall")

    # what people do to it
    def grab(self, now: float) -> None:
        self.body.grab(now)
        self.swing = self.spin = self.squash = 0.0
        self.player.play("held")

    def drag(self, x: float, y: float, now: float) -> None:
        self.body.drag(x, y, now)

    def release(self, now: float) -> None:
        self.body.release(now)
        self.swing = 0.0
        self.player.play("fall")

    def stroke(self) -> None:
        """Someone clicked it kindly."""
        if self.body.state == "ground":
            self.brain.do("happy", 2.1)

    def set_world(self, world: World) -> None:
        self.world = world
        if self.body.state == "ground" and not world.ledge_under(self.body.x, self.body.y):
            self.body.fall()
            self.player.play("fall")

    # time passing
    def tick(self, dt: float, now: float) -> None:
        dt = min(dt, 0.1) if self.busy else dt    # after a hiccup, never leap through the floor
        self.squash = max(0.0, self.squash - dt)
        state = self.body.state
        if state == "air":
            for _ in range(max(1, math.ceil(dt / 0.02))):
                if speed := self.body.step(dt / max(1, math.ceil(dt / 0.02)), self.world):
                    self.land(speed)
                    break
        elif state == "held":
            self.dangle(dt, now)
        else:
            self.live(dt)
        self.player.advance(dt)

    def land(self, speed: float) -> None:
        if not self.calm_motion and speed > SOFT:
            self.squash, self.weight = SQUASH, min(1.0, speed / 1800)
        self.brain.do("idle", 1.2)
        self.player.play("idle")

    def dangle(self, dt: float, now: float) -> None:
        if self.calm_motion:
            return
        want = max(-28.0, min(28.0, self.body.pull(now)[0] * 0.03))
        for _ in range(4):                        # small steps keep the spring steady
            self.spin += ((want - self.swing) * 130 - self.spin * 9) * dt / 4
            self.swing += self.spin * dt / 4

    def live(self, dt: float) -> None:
        self.brain.advance(dt)
        plan = self.brain.plan
        self.player.play(plan.act, plan.pace if plan.act == "walk" else 1.0)
        if plan.act != "walk":
            return
        b, edge = self.body, self.world.ledge_under(self.body.x, self.body.y)
        if edge is None:
            b.fall()
            self.player.play("fall")
            return
        lo, hi = self.world.span(b.x, b.y)
        lo, hi = max(lo, edge.x0) + b.half, min(hi, edge.x1) - b.half
        # Two screens side by side with level floors make one long floor
        for e in self.world.ledges:
            if abs(e.y - b.y) < 1:
                lo = min(lo, e.x0 + b.half) if abs(e.x1 - edge.x0) <= 1 else lo
                hi = max(hi, e.x1 - b.half) if abs(e.x0 - edge.x1) <= 1 else hi
        b.x += plan.way * WALK * plan.pace * dt
        if b.x <= lo or b.x >= hi:
            b.x = lo if b.x <= lo else hi
            plan.way = 1 if b.x == lo else -1
        self.flip = plan.way < 0

    @property
    def busy(self) -> bool:
        return self.body.state != "ground" or self.brain.plan.act == "walk" or self.squash > 0

    @property
    def wait(self) -> float:
        """Seconds until it needs attention again. Long waits are what keep it light."""
        if self.body.state != "ground" or self.squash > 0:
            return 1 / 60
        if self.brain.plan.act == "walk":
            return 1 / 30
        return max(0.01, min(self.player.due, self.brain.plan.left, 1.0))

    @property
    def shape(self) -> tuple[float, float]:
        """How wide and tall to draw it, for the squash on landing."""
        if self.squash <= 0:
            return 1.0, 1.0
        k = math.sin(math.pi * self.squash / SQUASH) * 0.2 * self.weight
        return 1 + k * 0.7, 1 - k
