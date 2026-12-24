"""What pets have to tell you, one sign at a time."""
from dataclasses import dataclass

LONGEST = 80


@dataclass(frozen=True)
class Message:
    kind: str               # result, say, nudge, chat, break or alarm
    text: str
    mark: str = ""          # tick or cross
    button: str = ""
    secs: float = 20.0      # how long to show it while someone is there
    pet: str = ""           # who says it, or anyone
    about: object = None    # the alarm it came from


def tidy(text: object) -> str:
    """One short line of plain text, whatever was sent."""
    line = " ".join("".join(c if c.isprintable() else " " for c in str(text)).split())
    return line if len(line) <= LONGEST else line[:LONGEST - 1].rstrip() + "…"


def result(ok: bool, text: object) -> Message:
    return Message("result", tidy(text), "tick" if ok else "cross", secs=30)


class Inbox:
    def __init__(self) -> None:
        self.waiting: list[Message] = []

    def add(self, m: Message) -> None:
        if m.text:
            self.waiting = [*self.waiting, m][-50:]

    def next(self) -> Message | None:
        """Several results become one visit."""
        if not self.waiting:
            return None
        results = [m for m in self.waiting if m.kind == "result"]
        if len(results) < 2:
            return self.waiting.pop(0)
        self.waiting = [m for m in self.waiting if m.kind != "result"]
        bad = sum(m.mark == "cross" for m in results)
        good = len(results) - bad
        parts = [f"{good} finished"] * bool(good) + [f"{bad} failed"] * bool(bad)
        return Message("result", ", ".join(parts), "cross" if bad else "tick", secs=30)
