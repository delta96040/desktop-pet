"""Gentle reminders, based on active time. All start switched off."""
import math

KINDS = {               # name in menus, what the pet's sign says, active minutes between
    "water": ("Drink water", "Time for some water?", 60),
    "stretch": ("Stretch", "Time to stretch?", 50),
    "eyes": ("Rest your eyes", "Look far away for a bit?", 30),
    "posture": ("Sit up", "Sitting comfortably?", 40),
}
EVERY = (15, 20, 30, 40, 50, 60, 90, 120)      # minutes to choose from
PER_HOUR = 2            # unless you ask for one more often than that
HERE = 60.0             # touched within this many seconds means active
RESTED = 300.0          # this long away counts as a break
IGNORED = 2             # after this many ignored in one day, stop for the day


class Nudges:
    def __init__(self, saved: object = None) -> None:
        d = saved if isinstance(saved, dict) else {}
        on = d.get("on")
        self.on = [k for k in KINDS if isinstance(on, list) and k in on]
        mine = d.get("every") if isinstance(d.get("every"), dict) else {}
        self.every = {k: mine[k] if mine.get(k) in EVERY else KINDS[k][2] for k in KINDS}
        self.quiet_day = str(d.get("quiet_day", ""))     # a date with no more reminders
        self.active = dict.fromkeys(KINDS, 0.0)
        self.sent: list[float] = []
        self.ignored, self.day = 0, ""

    def switch(self, kind: str, on: bool) -> None:
        self.on = [k for k in KINDS if (on if k == kind else k in self.on)]
        self.active[kind] = 0.0

    def set_every(self, kind: str, minutes: int) -> None:
        self.every[kind], self.active[kind] = minutes, 0.0

    @property
    def most(self) -> int:
        return max([PER_HOUR, *(math.ceil(60 / self.every[k]) for k in self.on)])

    def tick(self, dt: float, idle: float) -> None:
        """Count active time. A real break starts everything but water again."""
        if idle >= RESTED:
            for k in KINDS:
                if k != "water":
                    self.active[k] = 0.0
        elif idle < HERE:
            for k in self.on:
                self.active[k] += dt

    def due(self, now: float, today: str) -> str:
        """The reminder most overdue, if one may be shown now."""
        if today != self.day:
            self.day, self.ignored = today, 0
        self.sent = [t for t in self.sent if 0 <= now - t < 3600]
        if today == self.quiet_day or len(self.sent) >= self.most:
            return ""
        over = {k: self.active[k] / (self.every[k] * 60) for k in self.on}
        kind = max(over, key=over.get, default="")
        return kind if kind and over[kind] >= 1 else ""

    def show(self, kind: str, now: float) -> str:
        self.active[kind] = 0.0
        self.sent.append(now)
        return KINDS[kind][1]

    def answered(self, seen: bool, today: str) -> None:
        self.ignored = 0 if seen else self.ignored + 1
        if self.ignored >= IGNORED:
            self.quiet_day = today

    def not_today(self, today: str) -> None:
        self.quiet_day = today

    def as_dict(self) -> dict:
        return {"on": self.on, "every": self.every, "quiet_day": self.quiet_day}
