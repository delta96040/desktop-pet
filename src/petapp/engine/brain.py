"""Decides what a pet does next when nobody is touching it."""
import random
from dataclasses import dataclass

LEVELS = ("Still", "Calm", "Playful")
WALK = 58.0  # points per second that match the feet

QUIET_MOVES = ("idle", "sit", "sleep")  # all it does with Reduce Motion on

# activity: (how likely, shortest, longest) in seconds
MOODS = {
    "Still": {"sit": (3, 20, 60), "sleep": (2, 40, 120)},
    "Calm": {"idle": (5, 4, 10), "walk": (3, 2, 6), "climb": (2, 10, 20), "sit": (3, 8, 25), "sleep": (1, 20, 60)},
    "Playful": {"idle": (3, 1.5, 4), "walk": (5, 2, 7), "climb": (3, 10, 20), "happy": (2, 1.4, 2.8), "sit": (1, 3, 8)},
}


@dataclass
class Plan:
    act: str
    left: float       # seconds
    way: int = 1      # 1 right, -1 left
    pace: float = 1.0


class Brain:
    def __init__(self, level: str = "Calm", rng: random.Random | None = None) -> None:
        self.level, self.rng = level, rng or random.Random()
        self.plan, self.reduced = Plan("idle", 2.0), False

    def set_level(self, level: str) -> None:
        self.level = level
        self.choose()

    def choose(self) -> None:
        mood = {a: m for a, m in MOODS[self.level].items() if not self.reduced or a in QUIET_MOVES}
        options = [a for a in mood if a != self.plan.act] or list(mood)
        act = self.rng.choices(options, [mood[a][0] for a in options])[0]
        _, low, high = mood[act]
        self.plan = Plan(act, self.rng.uniform(low, high), self.rng.choice((-1, 1)),
                         1.7 if self.level == "Playful" else 1.0)

    def do(self, act: str, secs: float) -> None:
        self.plan = Plan(act, secs, self.plan.way)

    def advance(self, dt: float) -> None:
        self.plan.left -= dt
        if self.plan.left <= 0:
            self.choose()
