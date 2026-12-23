"""Clips are short animations. A player steps through one."""
from dataclasses import dataclass

# What to play when a pet doesn't have a clip
STAND_IN = {"walk": "idle", "happy": "idle", "sleep": "sit", "sit": "idle", "held": "fall", "fall": "idle",
            "climb": "walk", "hang": "held", "tap": "idle"}


@dataclass(frozen=True)
class Clip:
    first: int               # index of its first picture
    ms: tuple[int, ...]      # how long each picture shows
    ground: int              # where the feet are, in pixels from the top
    top: int                 # highest point, in pixels from the top. For "hang", its hands
    reach: int = 0           # how far it stretches to the right of its middle


class Player:
    def __init__(self, clips: dict[str, Clip]) -> None:
        self.clips = clips
        self.name, self.index, self.left, self.rate, self.loops = "", 0, 0.0, 1.0, 0
        self.play("idle")

    def play(self, name: str, rate: float = 1.0) -> None:
        while name not in self.clips:
            name = STAND_IN.get(name, "idle")
        self.rate = rate
        if name != self.name:
            self.name, self.index, self.loops = name, 0, 0
            self.left = self.clip.ms[0] / 1000

    @property
    def clip(self) -> Clip:
        return self.clips[self.name]

    @property
    def picture(self) -> int:
        return self.clip.first + self.index

    def advance(self, dt: float) -> None:
        self.left -= dt * self.rate
        while self.left <= 1e-6:
            self.index += 1
            if self.index == len(self.clip.ms):
                self.index, self.loops = 0, self.loops + 1
            self.left += self.clip.ms[self.index] / 1000

    @property
    def due(self) -> float:
        """Seconds until the picture changes."""
        return self.left / self.rate
