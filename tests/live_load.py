"""Measures one activity of one pet for 10 seconds. usage: live_load.py sit|idle|walk|sleep|focus [profile]"""
import cProfile
import json
import os
import pstats
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
os.environ["PETAPP_DATA"] = tempfile.mkdtemp()
Path(os.environ["PETAPP_DATA"], "settings.json").write_text(json.dumps(
    {"version": 2, "quiet": {"on": False}, "pets": {"tabby": {"out": True, "x": 500, "y": 900}}}))
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from petapp.app import App
from petapp.platform import system

act, deep = sys.argv[1], "profile" in sys.argv[2:]
qt = QApplication([])
qt.setQuitOnLastWindowClosed(False)
system.start()
system.idle_seconds = lambda: 0.0        # count as present, or the pet goes to sleep and the reading means nothing
app = App()
app.start()
pet, prof, mark = app.out["tabby"].pet, cProfile.Profile(), [0.0, 0.0]


def begin() -> None:
    if act == "focus":
        app.start_focus(25, "tabby")
    else:
        pet.brain.do(act, 60)
    app.out["tabby"].wake()
    choose = pet.brain.choose

    def told() -> None:                  # a push, a stroke or a closing window ends the activity, and spoils the reading
        choose()
        print(f"interrupted: now {pet.brain.plan.act}, body {pet.body.state}")
    pet.brain.choose = told
    mark[:] = [time.process_time(), time.perf_counter()]
    if deep:
        prof.enable()


def end() -> None:
    prof.disable()
    used = 100 * (time.process_time() - mark[0]) / (time.perf_counter() - mark[1])
    print(f"{act}: {used:.1f}% of one core (still {pet.brain.plan.act}, mood '{pet.mood}')")
    if deep:
        pstats.Stats(prof).sort_stats("tottime").print_stats(12)
    app.send_home("tabby")
    qt.quit()


QTimer.singleShot(2000, begin)
QTimer.singleShot(12000, end)
qt.exec()
