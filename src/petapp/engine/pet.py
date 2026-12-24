"""One living pet: body, brain and clips together. No screen code here."""
import math
import random
from dataclasses import replace

from petapp.engine.body import SOFT, Body
from petapp.engine.brain import Brain
from petapp.engine.clips import Clip, Player
from petapp.engine.nature import Nature
from petapp.engine.travel import Travel
from petapp.engine.world import World

SQUASH = 0.22  # seconds
LEAP = 0.3     # one jump on the spot
ASKS = {"Walk": ("walk", 8), "Climb": ("climb", 15), "Dance": ("dance", 6), "Sit": ("sit", 30), "Sleep": ("sleep", 60)}
MOODS = {"typing": "tap", "listening": "idle", "settled": "sit", "away": "sleep",
         "focus": "sit", "break": "idle"}         # what it does when something other than its own mind decides


class Pet(Travel):
    def __init__(self, clips: dict[str, Clip], world: World, x: float, y: float, half: float,
                 level: str = "Calm", rng: random.Random | None = None, tall: float = 110.0,
                 reach: float | None = None, hang_length: float | None = None,
                 nature: Nature = Nature()) -> None:
        super().__init__()
        self.world, self.body = world, Body(x, y, half)
        self.brain, self.player = Brain(level, rng, nature), Player(clips)
        self.tall, self.reach, self.hang_length = tall, reach or half, hang_length or tall
        self.flip, self.calm_motion = False, False
        self.swing = self.spin = 0.0              # held: angle in degrees, and how fast it changes
        self.squash, self.weight = 0.0, 0.0       # landing: seconds left, and how hard
        self.thrown = False                       # in the air because a person let go of it
        self.mood, self.pleased = "", 0.0         # pleased: seconds of cheering left
        self.order: tuple[str, float] | None = None            # what someone just asked for, and for how long
        self.asked = self.dancing = self.leap = 0.0            # seconds left of each
        self.player.play("fall")

    # what people do to it
    def grab(self, now: float) -> None:
        self.body.grab(now)
        self.target = self.hop = None
        self.swing = self.spin = self.squash = 0.0
        self.player.play("held")

    def drag(self, x: float, y: float, now: float) -> None:
        self.body.drag(x, y, now)

    def release(self, now: float) -> None:
        self.body.release(now)
        self.swing = 0.0
        self.player.play("fall")
        if not self.calm_motion:
            self.thrown = not self.hold_on()
            if self.brain.level != "Still" and self.brain.next[:1] != ["climb"]:
                self.brain.next = ["climb", "walk"]           # being played with wakes it up

    def stroke(self) -> None:
        """Someone clicked it kindly."""
        if self.body.state == "ground":
            self.cheer(2.1)

    def ask(self, name: str) -> None:
        """Picked from its menu. It comes down first if it's up somewhere, and nothing else gets in the way."""
        self.order, self.pleased, self.dancing = ASKS[name], 0.0, 0.0
        if self.body.state in ("wall", "hang", "hop"):
            self.let_go()

    def jump(self) -> None:
        if self.body.state == "ground" and self.leap <= 0 and not self.calm_motion:
            self.leap = LEAP

    @property
    def lift(self) -> float:
        """How far off the ground a jump has it."""
        up = self.leap > 0 and self.body.state == "ground"
        return math.sin(math.pi * self.leap / LEAP) * min(26.0, self.tall * 0.2) if up else 0.0

    def cheer(self, secs: float) -> None:
        self.pleased = secs

    def set_mood(self, mood: str) -> None:
        if mood != self.mood:
            self.mood = mood
            if not mood and self.asked <= 0:
                self.brain.do("idle", 1.5)

    def set_nature(self, nature: Nature) -> None:
        """Takes effect at once: what it's doing now ends within a second."""
        faster = nature.pace / self.brain.nature.pace
        self.brain.nature = nature
        self.brain.plan = replace(self.brain.plan, left=min(self.brain.plan.left, 1.0), pace=self.brain.plan.pace * faster)

    def wear(self, clips: dict[str, Clip]) -> None:
        """New pictures for the same moves."""
        now = self.player
        self.player = Player(clips)
        self.player.play(now.name, now.rate)

    def set_size(self, half: float, tall: float, reach: float, hang_length: float) -> None:
        if self.body.state == "hang":
            self.body.y += hang_length - self.hang_length      # its hands stay where they are
        self.body.half, self.tall, self.reach, self.hang_length = half, tall, reach, hang_length

    def set_world(self, world: World) -> None:
        old, self.world = self.world, world
        self.ride(old, world)

    def reduce_motion(self, on: bool) -> None:
        self.calm_motion = self.brain.reduced = on

    # time passing
    def tick(self, dt: float, now: float) -> None:
        dt = min(dt, 0.1) if self.busy else dt    # after a hiccup, never leap through the floor
        self.squash, self.leap = max(0.0, self.squash - dt), max(0.0, self.leap - dt)
        self.asked = max(0.0, self.asked - dt)
        state = self.body.state
        if state == "air":
            for _ in range(max(1, math.ceil(dt / 0.02))):
                if speed := self.body.step(dt / max(1, math.ceil(dt / 0.02)), self.world):
                    self.land(speed)
                    break
                if self.thrown and self.body.bumped and self.catch_side():
                    break
            self.thrown = self.thrown and self.body.state == "air"
        elif state == "held":
            self.dangle(dt, now)
        elif state == "wall":
            self.climb(dt)
        elif state == "hop":
            self.round_the_corner(dt)
        elif state == "hang":
            self.hang(dt)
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
        if self.order:
            (act, secs), self.order = self.order, None
            self.asked, self.brain.next = secs, []
            self.dancing = secs if act == "dance" else 0.0
            self.brain.do("happy" if act == "dance" else act, secs)
        if self.dancing > 0:
            self.dancing -= dt
            self.player.play("happy")
            if self.leap <= 0:
                self.flip = not self.flip
                self.jump()
            return
        if self.pleased > 0:
            self.pleased -= dt
            self.player.play("happy")
            return
        if self.mood and self.asked <= 0:
            self.player.play(MOODS[self.mood])
            return
        self.brain.advance(dt)
        plan = self.brain.plan
        moving = plan.act in ("walk", "climb")
        self.player.play("walk" if moving else plan.act, plan.pace if moving else 1.0)
        if moving:
            self.walk(dt)

    @property
    def busy(self) -> bool:
        return self.wait < 0.05

    @property
    def wait(self) -> float:
        """Seconds until it needs attention again. Long waits are what keep it light."""
        state = self.body.state
        if state in ("air", "held", "hop") or self.squash > 0 or self.leap > 0 or self.order:
            return 1 / 60
        if state == "hang":
            left = self.left
        elif state == "ground" and (self.pleased > 0 or self.mood and self.asked <= 0):
            left = self.pleased if self.pleased > 0 else 1.0
        elif state == "wall" or self.brain.plan.act in ("walk", "climb"):
            return 1 / 25                         # moving the window is what costs most
        else:
            left = self.brain.plan.left
        return max(0.01, min(self.player.due, left, 1.0))

    @property
    def shape(self) -> tuple[float, float]:
        """How wide and tall to draw it, for the squash on landing."""
        if self.squash <= 0:
            return 1.0, 1.0
        k = math.sin(math.pi * self.squash / SQUASH) * 0.2 * self.weight
        return 1 + k * 0.7, 1 - k
