"""Twitch mode with the real Twitch, on the real screen. Joins Twitch's own channel as a guest that can only read, then uses
made-up viewers. Real viewers' names are never printed or kept. About 40 seconds. usage: live_stream.py folder"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
os.environ["PETAPP_DATA"] = tempfile.mkdtemp()
Path(os.environ["PETAPP_DATA"], "settings.json").write_text(json.dumps({"version": 2, "quiet": {"on": False}, "pets": {"slime": {"out": False}}}))
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import QApplication

from petapp.app import App
from petapp.features.stream import Line
from petapp.platform import system
from petapp.ui import chat

out, good = Path(sys.argv[1]), []
out.mkdir(parents=True, exist_ok=True)
qt = QApplication([])
qt.setQuitOnLastWindowClosed(False)
system.start()
app = App()
app.look_around()
stream = app.stream
real, count = stream.chat.heard, [0]
stream.chat.heard = lambda _line: count.__setitem__(0, count[0] + 1)      # counted, not looked at


def wait(secs: float, test=None) -> bool:
    end = time.monotonic() + secs
    while time.monotonic() < end:
        loop = QEventLoop()
        QTimer.singleShot(50 if test else round(secs * 1000), loop.quit)
        loop.exec()
        if test and test():
            return True
    return False


def check(name: str, ok: bool, more: object = "") -> None:
    good.append(bool(ok))
    print("PASS" if ok else "FAIL", name, more, flush=True)


began = time.monotonic()
stream.start("twitch")
check("joins Twitch's own channel", wait(12, lambda: stream.chat.state == chat.ON), f"in {time.monotonic() - began:.1f} s, encrypted: {stream.chat.socket and stream.chat.socket.isEncrypted()}")
wait(2)
stream.start("no_such_channel_zq81x")
check("says when a channel doesn't exist", wait(15, lambda: stream.chat.state == chat.NOBODY), stream.chat.state)

stream.start("twitch")
check("joins again afterwards", wait(12, lambda: stream.chat.state == chat.ON), f"{count[0]} messages seen")
names = ("Marlowe", "PixelTamsin", "oat_milk_99", "Bea", "Jun", "QuietOtter", "VeryLongViewerName_2026xx", "Ravi", "Nils", "Dot")
for n in names:
    real(Line("PRIVMSG", n.lower(), n, "hello"))
check("ten viewers, ten pets", len(stream.pets) == 10)
wait(3)
used, began = time.process_time(), time.monotonic()
wait(8)
load = 100 * (time.process_time() - used) / (time.monotonic() - began)
import subprocess
memory = 0 if sys.platform == "win32" else int(subprocess.check_output(["ps", "-o", "rss=", "-p", str(os.getpid())])) / 1024
kinds = len({w.kind for w in stream.pets.values()})
check("what it costs", load < 40, f"{load:.1f}% of one core and {memory:.0f} MB, with {kinds} different pets")
sheet = QPixmap(1200, 420)
sheet.fill("#8FA6B8")
p = QPainter(sheet)
for i, w in enumerate(stream.pets.values()):
    p.drawPixmap(20 + i % 5 * 235, 5 + i // 5 * 205, w.grab())
p.end()
sheet.save(str(out / "viewers.png"))
stream.stop()
check("everyone goes home", not stream.pets and stream.chat.state == chat.OFF)
sys.exit(0 if all(good) else 1)
