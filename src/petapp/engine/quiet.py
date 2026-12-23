"""The Quiet Engine: the one place that decides when pets hide, settle down or greet you."""
from dataclasses import dataclass, field

TAPPING = 1.5           # seconds after a key press that still count as typing
PAUSE = 10.0            # a longer gap ends a stretch of typing
SETTLE_AFTER = 120.0    # steady typing before the pet sits down
AWAY_AFTER = 600.0
BACK = 5.0


@dataclass(frozen=True)
class Signals:
    """What the system tells us. Used live and never saved."""
    keys: int                  # how many keys have been pressed, never which
    idle: float                # seconds since anything was touched
    full_screen: bool = False
    front_app: str = ""


@dataclass
class Rules:
    on: bool = True            # "Stay quiet while I work"
    full_screen: bool = True
    typing: bool = True
    apps: list[str] = field(default_factory=list)   # stay hidden while one of these is in front

    @classmethod
    def read(cls, saved: object, usual_apps: list[str]) -> "Rules":
        d = saved if isinstance(saved, dict) else {}
        flag = lambda name: d.get(name) is not False
        apps = d.get("apps")
        return cls(flag("on"), flag("full_screen"), flag("typing"),
                   [str(a) for a in apps] if isinstance(apps, list) else list(usual_apps))

    def as_dict(self) -> dict:
        return {"on": self.on, "full_screen": self.full_screen, "typing": self.typing, "apps": self.apps}


@dataclass(frozen=True)
class Verdict:
    hidden: str = ""           # why: "asked", "full screen", "app", or empty for not hidden
    mood: str = ""             # typing, listening, settled, away, or empty for normal life
    greet: bool = False        # they just came back


class Quiet:
    def __init__(self, rules: Rules) -> None:
        self.rules, self.asked = rules, False      # asked: hidden by the hotkey or the menu
        self.keys: int | None = None
        self.last_key = self.began = float("-inf")
        self.away = False

    def judge(self, s: Signals, now: float) -> Verdict:
        self.count(s.keys, now)
        greet = False
        if s.idle >= AWAY_AFTER:
            self.away = True
        elif self.away and s.idle < BACK:
            self.away, greet = False, True
        return Verdict(self.reason(s), self.mood(now), greet)

    def count(self, keys: int, now: float) -> None:
        if self.keys is not None and keys != self.keys:
            if now - self.last_key > PAUSE:
                self.began = now
            self.last_key = now
        self.keys = keys

    def reason(self, s: Signals) -> str:
        if self.asked:
            return "asked"
        if self.rules.on and self.rules.full_screen and s.full_screen:
            return "full screen"
        if self.rules.on and s.front_app and s.front_app in self.rules.apps:
            return "app"
        return ""

    def mood(self, now: float) -> str:
        if self.away:
            return "away"
        if not (self.rules.on and self.rules.typing) or now - self.last_key > PAUSE:
            return ""
        if self.last_key - self.began >= SETTLE_AFTER:
            return "settled"
        return "typing" if now - self.last_key <= TAPPING else "listening"
