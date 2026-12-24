"""Makes the app's three small sounds from scratch. usage: python art/sounds.py"""
import math
import struct
import wave
from pathlib import Path

OUT, RATE = Path(__file__).resolve().parent.parent / "src/petapp/resources/sounds", 22050


def tone(secs: float, start: float, end: float, loud: float = 0.22, bright: float = 0.25) -> list[float]:
    """A soft note that slides from one pitch to another."""
    out, angle, n = [], 0.0, int(secs * RATE)
    for i in range(n):
        t = i / n
        angle += math.tau * (start * (end / start) ** t) / RATE
        shape = min(1.0, i / (0.006 * RATE)) * (1 - t) ** 2
        out.append(loud * shape * (math.sin(angle) + bright * math.sin(2 * angle)))
    return out


def save(name: str, *notes: list[float]) -> None:
    samples = [s for note in notes for s in note] + [0.0] * int(0.02 * RATE)
    with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", ""))
        w.writeframes(b"".join(struct.pack("<h", round(32000 * max(-1.0, min(1.0, s)))) for s in samples))


OUT.mkdir(parents=True, exist_ok=True)
save("up", tone(0.13, 420, 760))
save("land", tone(0.11, 230, 120, 0.3, 0.1))
save("cheer", tone(0.09, 660, 700), tone(0.09, 830, 880), tone(0.17, 990, 1050))
