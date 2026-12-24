"""Focus sessions. The planned end is saved, not a countdown, so sleep and restarts don't break it."""
LENGTHS = (15, 25, 50)
BREAK = 300.0           # seconds
STALE = 600.0           # ended longer ago than this, while the app was closed: say nothing
KEEP = 200


class Focus:
    def __init__(self, saved: object = None) -> None:
        d = saved if isinstance(saved, dict) else {}
        self.minutes = d.get("minutes") if d.get("minutes") in LENGTHS else 25
        self.past = [s for s in d.get("past", []) if isinstance(s, dict)][-KEEP:] if isinstance(d.get("past"), list) else []
        self.began = self.end = 0.0
        self.pet = ""
        now = d.get("now")
        if isinstance(now, dict):
            try:
                self.began, self.end, self.pet = float(now["began"]), float(now["end"]), str(now["pet"])
            except (KeyError, TypeError, ValueError):
                self.began = self.end = 0.0
            if not 0 < self.end - self.began <= max(LENGTHS) * 60:
                self.began = self.end = 0.0

    @property
    def running(self) -> bool:
        return self.end > 0

    def start(self, minutes: int, pet: str, now: float) -> None:
        self.minutes, self.pet = minutes, pet
        self.began, self.end = now, now + minutes * 60

    def left(self, now: float) -> float:
        """Seconds left. If the clock was set back, never more than the whole session."""
        return min(max(0.0, self.end - now), self.end - self.began)

    def burnt(self, now: float) -> float:
        """How much of the match is left, 1 to 0."""
        return self.left(now) / (self.end - self.began) if self.running else 1.0

    def stop(self, now: float) -> None:
        if self.running:
            self._close(now, False)

    def finished(self, now: float) -> str:
        """Empty while it runs. "now" when it has just ended, "long ago" when nobody was there to see."""
        if not self.running or now < self.end:
            return ""
        late = now - self.end > STALE
        self._close(self.end, True)
        return "long ago" if late else "now"

    def _close(self, at: float, whole: bool) -> None:
        self.past = [*self.past, {"began": round(self.began), "ended": round(at), "whole": whole}][-KEEP:]
        self.began = self.end = 0.0

    def as_dict(self) -> dict:
        d = {"minutes": self.minutes, "past": self.past}
        if self.running:
            d["now"] = {"began": self.began, "end": self.end, "pet": self.pet}
        return d


def clock(seconds: float) -> str:
    whole = -int(-seconds // 1)          # round up, so it shows 25:00 at the start and 0:00 only at the end
    return f"{whole // 60}:{whole % 60:02}"
