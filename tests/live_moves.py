"""Brings a pet out on the real screen and photographs only its own window as it shows off. About a minute.

usage: live_moves.py folder
"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
os.environ["PETAPP_DATA"] = tempfile.mkdtemp()
Path(os.environ["PETAPP_DATA"], "settings.json").write_text(json.dumps(
    {"version": 2, "quiet": {"on": False}, "pets": {"tabby": {"out": False, "x": 300, "y": 900, "nature": {"speed": 100}}}}))
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from petapp.app import App
from petapp.platform import system

out, want = Path(sys.argv[1]), {"happy", "walk", "climb", "hang", "fall", "sit"}
qt = QApplication([])
qt.setQuitOnLastWindowClosed(False)
system.start()
system.idle_seconds = lambda: 0.0
app, seen, began = App(), {}, time.monotonic()
app.start()
app.toggle("tabby")
w = app.out["tabby"]


def look() -> None:
    name, b = w.pet.player.name, w.pet.body
    if name not in seen:
        seen[name] = b.state
        w.grab().save(str(out / f"move-{name}.png"))
        g = w.geometry()
        print(f"{time.monotonic() - began:5.1f} s  {name:6} {b.state:7} feet at {b.x:.0f}, {b.y:.0f}  window {g.x()}, {g.y()}  shown {w.isVisible()}", flush=True)
    if want <= set(seen) or time.monotonic() - began > 75:
        print("PASS" if want <= set(seen) else "FAIL", "showed", sorted(seen))
        app.send_home("tabby")
        qt.exit(0 if want <= set(seen) else 1)


timer = QTimer(interval=60, timeout=look)
timer.start()
sys.exit(qt.exec())
