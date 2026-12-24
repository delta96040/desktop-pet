"""The odd remark. How often depends on the pet's chattiness, and only time you're at the screen counts."""
import random


class Chatter:
    def __init__(self, rng: random.Random | None = None) -> None:
        self.rng = rng or random.Random()
        self.wait: dict[str, float] = {}          # seconds until each pet may speak
        self.said: dict[str, str] = {}

    def due(self, dt: float, pets: dict[str, tuple[float, tuple[str, ...]]], may: bool) -> tuple[str, str] | None:
        """pets: usual silence in seconds, and lines. Returns (pet, line) when one speaks."""
        self.wait = {k: v for k, v in self.wait.items() if k in pets}
        for pet, (silence, lines) in pets.items():
            if not silence or not lines:
                self.wait.pop(pet, None)
                continue
            left = min(self.wait.get(pet, self.rng.uniform(0.4, 1.2) * silence), 1.5 * silence) - dt
            self.wait[pet] = left
            if left <= 0 and may:
                self.wait[pet] = self.rng.uniform(0.6, 1.5) * silence
                fresh = [x for x in lines if x != self.said.get(pet)] or list(lines)
                self.said[pet] = self.rng.choice(fresh)
                return pet, self.said[pet]
        return None
