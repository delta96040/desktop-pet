"""Runs the real app on real Mac windows of our own, in about 25 seconds. Not part of the normal tests.

usage: live_windows.py <picture folder> [ride]      "ride" does only the moving window, in 9 seconds
The app sees only the test's own window, and the pictures hold only that window and the pets.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

TARGET = r'''
import sys, math, time
from PySide6.QtWidgets import QApplication, QLabel, QWidget
from PySide6.QtCore import Qt, QTimer
import AppKit
app = QApplication([]); AppKit.NSApp.setActivationPolicy_(1)
class Win(QWidget):
    def closeEvent(self, e):
        print("window closed", "by a person" if e.spontaneous() else "by the test", file=sys.stderr, flush=True)
def make(x, y, w, h, colour):
    q = Win(); q.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
    q.setWindowFlag(Qt.WindowType.WindowDoesNotAcceptFocus); q.setWindowTitle("Pet test, closes by itself")
    q.setStyleSheet("background:" + colour); q.setGeometry(x, y, w, h); q.show(); q.raise_(); return q
s = app.primaryScreen().availableGeometry()
win = make(s.x() + 420, s.y() + 380, 560, 420, "white")
QLabel("Testing the desktop pets.\nThis window closes by itself in a few seconds.", win).setStyleSheet("color:#23202B;font-size:16px;padding:32px"); win.findChild(QLabel).show()
print("ready", flush=True)
began = None
def step():
    global began
    began = began or time.perf_counter(); t = time.perf_counter() - began
    if t < 4: win.move(s.x() + 420 + int(200 * math.sin(t * 2.2)), s.y() + 380 + int(60 * math.sin(t * 3.1)))
    else: win.close(); timer.stop()
timer = QTimer(timeout=step, interval=8); timer.setTimerType(Qt.TimerType.PreciseTimer)
import threading
def listen():
    for line in sys.stdin: QTimer.singleShot(0, app, timer.start if line.strip() == "move" else app.quit)
threading.Thread(target=listen, daemon=True).start()
QTimer.singleShot(30000, app.quit); app.exec()
'''


def main(out: Path, ride_only: bool) -> None:
    import tempfile
    os.environ["PETAPP_DATA"] = tempfile.mkdtemp()
    Path(os.environ["PETAPP_DATA"], "settings.json").write_text(json.dumps({"version": 2, "quiet": {"on": False}, "pets": {
        "tabby": {"out": True, "x": 520, "y": 380}, "shiba": {"out": True, "x": 200, "y": 700},
        "ninja-apprentice": {"out": True, "x": 1250, "y": 700}}}))
    helper = subprocess.Popen([sys.executable, "-c", TARGET], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    helper.stdout.readline()

    import Quartz
    from PIL import Image
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication

    from petapp.app import App
    from petapp.platform import system

    qt = QApplication([])
    qt.setQuitOnLastWindowClosed(False)
    system.start()
    floor = qt.primaryScreen().availableGeometry()
    real = system.windows
    ours = lambda: {w["kCGWindowNumber"] for w in Quartz.CGWindowListCopyWindowInfo(17, 0) if w["kCGWindowOwnerPID"] == helper.pid}
    time.sleep(1)
    allowed = ours()
    system.windows = lambda: [w for w in real() if w.id in allowed]
    app = App()
    app.start()
    pets = {k: w.pet for k, w in app.out.items()}
    seen, slips, cpu = {k: set() for k in pets}, [], {}
    mark = [time.process_time(), time.perf_counter()]

    def photo(name: str) -> None:
        """Photographs each of our own windows and puts them together, so nothing else is ever in the picture."""
        page = Image.new("RGBA", (int(floor.width()), int(floor.height())), (95, 127, 134, 255))
        mine = [w for w in Quartz.CGWindowListCopyWindowInfo(17, 0) if w["kCGWindowOwnerPID"] in (helper.pid, os.getpid())]
        for w in reversed(mine):
            b, shot = w["kCGWindowBounds"], out / "one.png"
            if b["Height"] < 60:
                continue
            subprocess.run(["/usr/sbin/screencapture", "-x", "-o", f"-l{w['kCGWindowNumber']}", str(shot)])
            if shot.exists():
                pic = Image.open(shot).convert("RGBA").resize((int(b["Width"]), int(b["Height"])))
                page.alpha_composite(pic, (max(0, int(b["X"] - floor.x())), max(0, int(b["Y"] - floor.y()))))
                shot.unlink()
        page.save(out / f"{name}.png")

    def measure(name: str) -> None:
        now = time.perf_counter()
        cpu[name] = 100 * (time.process_time() - mark[0]) / (now - mark[1])

    def reset() -> None:
        mark[:] = [time.process_time(), time.perf_counter()]

    def act(pet_id: str, name: str, secs: float) -> None:
        pets[pet_id].brain.do(name, secs)
        app.out[pet_id].wake()

    def sample() -> None:
        for k, p in pets.items():
            seen[k].add(p.body.state)
        w = app.watcher.windows
        riders = [p for p in pets.values() if p.body.state == "ground" and p.body.host]
        if moving[0] and w and riders and (fresh := system.windows()):
            slips.append(abs(fresh[0].box.y - riders[0].body.y) + abs(fresh[0].box.x - w[0].box.x))

    moving = [False]
    watch = QTimer(interval=101, timeout=sample)
    watch.start()

    def resting() -> None:
        for k in pets:
            act(k, "sit", 60)
        reset()

    def climbing() -> None:
        measure("three sitting")
        photo("1-sitting")
        for k in ("shiba", "ninja-apprentice"):
            act(k, "climb", 60)
        act("tabby", "walk", 60)
        reset()

    def ride() -> None:
        if not ride_only:
            measure("three walking and climbing")
            photo("3-climbed")
        for k in pets:
            act(k, "sit", 60)
        moving[0] = True
        system.button_down = lambda: True
        if helper.poll() is not None:
            print("STOPPED: the test window went away early, so this run proves nothing about riding")
            qt.quit()
            return
        helper.stdin.write("move\n")
        helper.stdin.flush()
        reset()

    def rode() -> None:
        measure("riding a moving window")
        photo("4-riding")

    def finish() -> None:
        photo("5-closed")
        for k, v in seen.items():
            print(k, "did", sorted(v), "now", pets[k].body.state, "on window" if pets[k].body.host else "on floor")
        print("processor, % of one core:", {k: round(v, 1) for k, v in cpu.items()})
        if slips:
            slips.sort()
            print(f"slip while riding: typical {slips[len(slips) // 2]:.0f}, worst {slips[-1]:.0f} points, {len(slips)} samples")
        qt.quit()

    steps = ((2.5, resting), (7, climbing), (10, lambda: photo("2-climbing")), (18, ride), (21.5, rode), (24, finish))
    if ride_only:
        steps = ((2.5, resting), (3, ride), (6.5, rode), (9, finish))
    for at, what in steps:
        QTimer.singleShot(int(at * 1000), what)
    QTimer.singleShot(30_000, qt.quit)            # whatever happens, never stay on the screen
    qt.exec()
    for k in list(app.out):
        app.send_home(k)
    print("window helper ended with", helper.poll())
    helper.kill()


if __name__ == "__main__":
    main(Path(sys.argv[1]), "ride" in sys.argv[2:])
