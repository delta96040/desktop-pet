"""Copies, things to ask, jumps and an alarm, in the real app on the real screen. Then what a crowd costs. Under a minute.
It never touches your mouse or keys. usage: live_crowd.py folder"""
import json
import os
import resource
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
os.environ["PETAPP_DATA"] = tempfile.mkdtemp()
Path(os.environ["PETAPP_DATA"], "settings.json").write_text(json.dumps(
    {"version": 2, "quiet": {"on": False}, "pets": {"shiba": {"out": True, "x": 700, "y": 900, "level": "Calm"}}}))
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import QApplication

from petapp.app import MOST, App
from petapp.features.alarms import Alarm
from petapp.platform import system
from petapp.platform.base import Item

out, good = Path(sys.argv[1]), []
out.mkdir(parents=True, exist_ok=True)
qt = QApplication([])
qt.setQuitOnLastWindowClosed(False)
system.start()
system.idle_seconds = lambda: 0.0
app = App()
app.desk.ring = lambda: rings.append(1)
rings: list[int] = []
app.start()
first = app.out["shiba"]


def wait(secs: float, test=None) -> bool:
    """Runs the app as usual, looking every now and then."""
    end = time.monotonic() + secs
    while time.monotonic() < end:
        loop = QEventLoop()
        QTimer.singleShot(round(min(secs, 0.03 if test else secs) * 1000), loop.quit)
        loop.exec()
        if test and test():
            return True
    return False


def check(name: str, ok: bool, more: object = "") -> None:
    good.append(bool(ok))
    print("PASS" if ok else "FAIL", name, more, flush=True)


def cost(secs: float) -> float:
    used, began = time.process_time(), time.monotonic()
    wait(secs)
    return 100 * (time.process_time() - used) / (time.monotonic() - began)


wait(3, lambda: first.pet.body.state == "ground")
one = cost(8)
twin = app.out[app.duplicate("shiba")]
check("a copy hops out", twin.isVisible() and twin.pet.body.state == "air")
check("and lands beside it", wait(3, lambda: twin.pet.body.state == "ground"), f"{twin.pet.body.x - first.pet.body.x:.0f} points away")
first.pet.ask("Dance")
first.wake()
check("dances", wait(3, lambda: first.pet.lift > 12))
first.grab().save(str(out / "dance.png"))
wait(7, lambda: first.pet.dancing <= 0 and not first.pet.lift)
first.pet.ask("Sit")
first.wake()
check("sits when asked", wait(3, lambda: first.pet.player.name == "sit"))
keys = [0]
system.keys_pressed = lambda: keys[0]
app.set_jumps("all")
twin.pet.ask("Sit")
twin.wake()
wait(1)
keys[0] += 1
check("both jump to a key", wait(0.4, lambda: first.pet.lift > 5 and twin.pet.lift > 5))
app.set_jumps("off")

if sys.platform == "darwin":
    from petapp.platform import macos
    picked = []
    items = [Item("Top", lambda: picked.append("top")), Item("Ask it to", more=(Item("Walk", lambda: picked.append("walk")), Item("Sit", lambda: picked.append("sit"))))]
    every = [i for item in items for i in (item, *item.more)]
    chosen = macos._Chosen.alloc().initWithItems_(every)
    menu = macos._menu(items, chosen, every)
    menu.itemAtIndex_(1).submenu().performActionForItemAtIndex_(1)
    chosen.picked and chosen.picked.action()
    check("the Mac menu opens a second one", picked == ["sit"], picked)

app.desk.alarms.list = [Alarm("16:00", "Call home", due=datetime.now().isoformat())]
check("an alarm shows its sign and rings", wait(4, lambda: app.desk.sign.isVisible() and rings), app.desk.sign.what.text)
app.desk.sign.grab().save(str(out / "alarm.png"))
app.desk.clicked(False)

while app.duplicate("shiba"):
    pass
wait(5)
lots = cost(10)
memory = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1 << 20 if sys.platform == "darwin" else 1 << 10)
check("a crowd fits", len(app.out) == MOST, f"{one:.1f}% of one core for 1 pet, {lots:.1f}% for {MOST}, {memory:.0f} MB at most")
shot = qt.primaryScreen().size()
sheet = QPixmap(shot)
sheet.fill("#8FA6B8")
p = QPainter(sheet)
for w in app.out.values():
    p.drawPixmap(w.pos(), w.grab())
p.end()
sheet.save(str(out / "crowd.png"))
for i in list(app.out):
    app.send_home(i)
sys.exit(0 if all(good) else 1)
