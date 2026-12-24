"""A pet's nature: seven sliders from 0 to 100. At 50 a slider changes nothing."""
from dataclasses import asdict, dataclass, fields


@dataclass(frozen=True)
class Nature:
    energy: int = 50
    curiosity: int = 50
    chattiness: int = 20
    clinginess: int = 50
    mischief: int = 50
    speed: int = 50
    size: int = 50

    def changed(self, saved: object) -> "Nature":
        """This nature with the user's own settings on top. Anything odd is ignored."""
        d = saved if isinstance(saved, dict) else {}
        return Nature(**{f.name: max(0, min(100, d[f.name])) if type(d.get(f.name)) is int else getattr(self, f.name)
                         for f in fields(self)})

    def as_dict(self) -> dict[str, int]:
        return asdict(self)

    @property
    def pace(self) -> float:
        return lean(self.speed, 1.7)

    @property
    def scale(self) -> float:
        return lean(self.size, 1.6)

    def weights(self, mood: dict[str, tuple]) -> dict[str, float]:
        """How likely each activity is, for a level that allows the ones in mood."""
        w = {a: float(m[0]) for a, m in mood.items()}
        more = {"walk": lean(self.energy, 2.5) * lean(self.curiosity, 1.5),
                "climb": lean(self.energy, 1.5) * lean(self.curiosity, 4),
                "happy": lean(self.energy, 2) * lean(self.mischief, 3),
                "sit": lean(self.energy, 1 / 1.8), "sleep": lean(self.energy, 1 / 8)}
        return {a: v * more.get(a, 1.0) for a, v in w.items()}

    @property
    def naps(self) -> float:
        """How much longer it sleeps each time."""
        return lean(self.energy, 1 / 1.7)

    @property
    def jumps(self) -> float:
        """How much more often it leaps off the end of a window."""
        return lean(self.mischief, 2.2)

    @property
    def follows(self) -> float:
        """Chance that a walk goes to your pointer. Below 0: the chance of keeping away from it."""
        return (self.clinginess - 50) / 50 * 0.95

    @property
    def silence(self) -> float:
        """Usual seconds between two things it says. 0 means it never speaks."""
        return 60 * 45 * (2 / 45) ** (self.chattiness / 100) if self.chattiness else 0.0


def lean(value: int, most: float) -> float:
    """1 in the middle, `most` at 100, and one over `most` at 0."""
    return most ** ((value - 50) / 50)


def sentence(name: str, n: Nature) -> str:
    """The nature in plain words, for the settings window."""
    def three(v: int, low: str, mid: str, high: str) -> str:
        return low if v < 34 else high if v > 66 else mid
    return (f"{name} {three(n.energy, 'naps most of the day', 'takes short walks', 'runs about')}, "
            f"{three(n.clinginess, 'keeps to itself', 'visits now and then', 'follows your pointer')} and "
            f"{'never speaks' if n.chattiness == 0 else three(n.chattiness, 'hardly speaks', 'says a line sometimes', 'chats a lot')}."
            + (" Expect trouble." if n.mischief > 66 else ""))
