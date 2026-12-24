"""Decides what a pet does next when nobody is touching it."""
import random
from collections.abc import Callable
from dataclasses import dataclass

from petapp.engine.nature import Nature

LEVELS = ("Still", "Calm", "Playful")
WALK = 58.0  # points per second that match the feet
NEAR, SHY = 90.0, 220.0  # close enough to your pointer, and too close for a pet that keeps its distance

QUIET_MOVES = ("idle", "sit", "sleep")  # all it does with Reduce Motion on

# activity: (how likely, shortest, longest) in seconds
MOODS = {
    "Still": {"sit": (3, 20, 60), "sleep": (2, 40, 120)},
    "Calm": {"idle": (4, 2, 6), "walk": (4, 2, 6), "climb": (3, 10, 20), "happy": (0.4, 1.4, 2.1),
             "sit": (2, 5, 12), "sleep": (0.5, 15, 30)},
    "Playful": {"idle": (3, 1.5, 4), "walk": (5, 2, 7), "climb": (3, 10, 20), "happy": (2, 1.4, 2.8), "sit": (1, 3, 8)},
}


@dataclass
class Plan:
    act: str
    left: float       # seconds
    way: int = 1      # 1 right, -1 left
    pace: float = 1.0


class Brain:
    def __init__(self, level: str = "Calm", rng: random.Random | None = None, nature: Nature = Nature()) -> None:
        self.level, self.rng, self.nature = level, rng or random.Random(), nature
        self.pointer: Callable[[], float | None] = lambda: None      # how far your pointer is, to the right
        self.plan, self.reduced = Plan("idle", 2.0), False
        self.next: list[str] = []         # things to do first, in this order

    def set_level(self, level: str) -> None:
        self.level = level
        self.choose()

    def show_off(self) -> None:
        """Someone just brought it out, so it shows what it can do before settling into its own ways."""
        self.next = ["happy", "climb", "sit", "walk"]

    def choose(self) -> None:
        mood = {a: m for a, m in MOODS[self.level].items() if not self.reduced or a in QUIET_MOVES}
        options = [a for a in mood if a != self.plan.act] or list(mood)
        likely = self.nature.weights(mood)
        pace = (1.7 if self.level == "Playful" else 1.0) * self.nature.pace
        while self.next:
            if (act := self.next.pop(0)) in mood:
                self.plan = Plan(act, self.rng.uniform(*mood[act][1:]), self.rng.choice((-1, 1)), pace)
                return
        if "walk" in mood and (visit := self.visit(pace)):
            self.plan = visit
            return
        act = self.rng.choices(options, [likely[a] for a in options])[0]
        _, low, high = mood[act]
        secs = self.rng.uniform(low, high) * (self.nature.naps if act == "sleep" else 1.0)
        self.plan = Plan(act, secs, self.rng.choice((-1, 1)), pace)

    def visit(self, pace: float) -> Plan | None:
        """Clingy pets come to your pointer. Pets that like their own space step away from it."""
        wish = self.nature.follows
        if self.rng.random() >= abs(wish) or (away := self.pointer()) is None:
            return None
        way = 1 if away > 0 else -1
        if wish > 0 and abs(away) > NEAR:
            return Plan("walk", min(12.0, (abs(away) - NEAR / 2) / (WALK * pace)), way, pace)
        if wish < 0 and abs(away) < SHY:
            return Plan("walk", (SHY - abs(away)) / (WALK * pace) + 0.5, -way, pace)
        return None

    def do(self, act: str, secs: float) -> None:
        self.plan = Plan(act, secs, self.plan.way)

    def advance(self, dt: float) -> None:
        self.plan.left -= dt
        if self.plan.left <= 0:
            self.choose()
