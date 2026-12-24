"""Alarms: a time, which days, and what to say. Unlike reminders, an alarm always gets through."""
import re
from dataclasses import dataclass
from datetime import datetime, timedelta

from petapp.features.messages import tidy

DAYS = {"once": range(7), "daily": range(7), "weekdays": range(5), "weekends": range(5, 7)}
MOST, LATE = 50, timedelta(hours=1)      # a repeating alarm this late, after sleep, is let go
SNOOZE = timedelta(minutes=10)


@dataclass
class Alarm:
    at: str = "09:00"
    text: str = ""
    days: str = "once"
    on: bool = True
    due: str = ""                        # the next time it rings, as local time

    @classmethod
    def read(cls, d: object) -> "Alarm | None":
        if not isinstance(d, dict) or not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", str(d.get("at"))) or d.get("days") not in DAYS:
            return None
        due = d.get("due")
        try:
            due = datetime.fromisoformat(due).replace(tzinfo=None).isoformat()
        except (TypeError, ValueError):
            due = ""
        return cls(d["at"], tidy(d.get("text", "")), d["days"], d.get("on") is True, due)

    def as_dict(self) -> dict:
        return dict(vars(self))

    def set_next(self, now: datetime) -> None:
        hour, minute = map(int, self.at.split(":"))
        first = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        self.due = next(t for n in range(8) if (t := first + timedelta(days=n)) > now and t.weekday() in DAYS[self.days]).isoformat()


class Alarms:
    def __init__(self, saved: object = None) -> None:
        d = saved if isinstance(saved, dict) else {}
        found = d.get("list") if isinstance(d.get("list"), list) else []
        self.list = [a for a in map(Alarm.read, found) if a][:MOST]
        self.sound = d.get("sound") is not False
        self.later: list[tuple[datetime, Alarm]] = []        # snoozed

    def as_dict(self) -> dict:
        return {"sound": self.sound, "list": [a.as_dict() for a in self.list]}

    def ringing(self, now: datetime) -> list[Alarm]:
        """The alarms whose time has come. Asking moves each on to its next time."""
        ring = [a for t, a in self.later if t <= now]
        self.later = [(t, a) for t, a in self.later if t > now]
        for a in self.list:
            if not a.on:
                continue
            if not a.due:
                a.set_next(now)
            elif (due := datetime.fromisoformat(a.due)) <= now:
                if a.days == "once":
                    a.on, a.due = False, ""
                    ring.append(a)
                else:
                    a.set_next(now)
                    if now - due < LATE:
                        ring.append(a)
        return ring

    def snooze(self, alarm: Alarm, now: datetime) -> None:
        self.later.append((now + SNOOZE, alarm))
