"""Throwaway: checks the floating pet on a Mac without touching the mouse. About 35 seconds.

usage: check_mac.py <picture folder> [pet command, default: this Python and floating_pet.py]
"""
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import AppKit
import Quartz

HERE = Path(__file__).resolve().parent
PET = sys.argv[2:] or [sys.executable, str(HERE / "floating_pet.py")]
OUT = Path(sys.argv[1])
TARGET = r'''
import sys, math, time
from PySide6.QtWidgets import *
from PySide6.QtCore import *
import AppKit
app = QApplication([]); AppKit.NSApp.setActivationPolicy_(1)
def make(x, y, w, h, colour, title):
    q = QWidget(); q.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
    q.setWindowFlag(Qt.WindowType.WindowDoesNotAcceptFocus); q.setWindowTitle(title)
    q.setStyleSheet("background:" + colour); q.setGeometry(x, y, w, h); q.show(); q.raise_(); return q
back = make(200, 120, 900, 640, "#5f7f86", "backdrop"); win = make(320, 340, 560, 300, "white", "target")
moving = sys.argv[1] == "move"; t0 = time.perf_counter()
def step():
    t = time.perf_counter() - t0 - 3
    if moving and 0 < t < 6: win.move(320 + int(200 * math.sin(t * 2.2)) , 340 + int(60 * math.sin(t * 3.1)))
timer = QTimer(timeout=step, interval=8); timer.setTimerType(Qt.TimerType.PreciseTimer); timer.start()
QTimer.singleShot(int(float(sys.argv[2]) * 1000), app.quit); app.exec()
'''
results = []


def ok(name: str, passed: bool, detail: str = "") -> None:
    results.append(passed)
    print("PASS" if passed else "FAIL", name, detail)


def on_screen() -> list[dict]:
    return list(Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionOnScreenOnly, 0))


def of(pid: int, wins: list[dict]) -> list[dict]:
    return [w for w in wins if w["kCGWindowOwnerPID"] == pid]


def hit(x: float, y: float) -> int:
    """Which window would get a click here? Cocoa counts from the bottom."""
    top = AppKit.NSScreen.screens()[0].frame().size.height
    return AppKit.NSWindow.windowNumberAtPoint_belowWindowWithWindowNumber_((x, top - y), 0)


def target(mode: str, secs: float) -> subprocess.Popen:
    return subprocess.Popen([sys.executable, "-c", TARGET, mode, str(secs)])


def pet(*args: str) -> subprocess.Popen:
    return subprocess.Popen([*PET, *args])


def wait_for(proc: subprocess.Popen, secs: float = 8) -> dict:
    end = time.time() + secs
    while time.time() < end:
        if found := of(proc.pid, on_screen()):
            return found[0]
        time.sleep(0.05)
    raise SystemExit("FAIL: a window never appeared")


def front() -> int:
    return AppKit.NSWorkspace.sharedWorkspace().frontmostApplication().processIdentifier()


def main() -> None:
    AppKit.NSApplication.sharedApplication()
    before = front()
    host = target("still", 16)
    wait_for(host)
    logs = {c: OUT / f"cpu-{c}.json" for c in ("idle", "walk")}
    # Two pets on one still window: processor use for each, measured at the same time
    pets = {c: pet("--clip", c, "--target", str(host.pid), "--seconds", "11", "--log", str(p)) for c, p in logs.items()}
    # Two more that pretend the pointer is on the pet, or on its empty corner
    body = pet("--target", str(host.pid), "--seconds", "9", "--pointer", "64,60")
    corner = pet("--target", str(host.pid), "--seconds", "9", "--pointer", "4,4", "--offset", "0.9")
    for p in (*pets.values(), body, corner):
        wait_for(p)
    time.sleep(1.5)

    wins = on_screen()
    order = [w["kCGWindowOwnerPID"] for w in wins]
    host_top = next(w for w in of(host.pid, wins) if w["kCGWindowBounds"]["Width"] < 700)
    ok("pet is above the test window", order.index(body.pid) < order.index(host.pid))
    ok("pet took no focus", front() not in [p.pid for p in (*pets.values(), body, corner)])

    b = of(body.pid, wins)[0]
    bb = b["kCGWindowBounds"]
    ok("click on the pet reaches the pet", hit(bb["X"] + 64, bb["Y"] + 60) == b["kCGWindowNumber"])
    c = of(corner.pid, wins)[0]
    cb = c["kCGWindowBounds"]
    ok("click beside the pet goes to what is behind",
       hit(cb["X"] + 4, cb["Y"] + 4) in [w["kCGWindowNumber"] for w in of(host.pid, wins)])
    i = of(pets["idle"].pid, wins)[0]
    gap = i["kCGWindowBounds"]["Y"] + 121 - host_top["kCGWindowBounds"]["Y"]
    ok("feet are on the window edge", 0 <= gap <= 2, f"overlap {gap} points")
    subprocess.run(["/usr/sbin/screencapture", "-x", "-R200,120,900,640", str(OUT / "still.png")], check=True)

    for p in (*pets.values(), body, corner, host):
        p.wait(timeout=25)
    for clip, limit in (("idle", 1.0), ("walk", 5.0)):
        r = json.loads(logs[clip].read_text())
        ok(f"processor use, {clip}", r["cpu_percent"] < limit,
           f"{r['cpu_percent']}% of one core (goal under {limit}%), window list {r['window_list_ms']} ms")

    # A window dragged fast, with the pet on it. Both positions come from the same snapshot.
    host = target("move", 10)
    wait_for(host)
    rider = pet("--target", str(host.pid), "--seconds", "9", "--button", "--log", str(OUT / "cpu-ride.json"))
    wait_for(rider)
    time.sleep(1)
    slips, speeds, last, shot, end = [], [], None, False, time.time() + 7
    while time.time() < end:
        now = time.perf_counter()
        wins = on_screen()
        try:
            h = next(w for w in of(host.pid, wins) if w["kCGWindowBounds"]["Width"] < 700)["kCGWindowBounds"]
            r = of(rider.pid, wins)[0]["kCGWindowBounds"]
        except (StopIteration, IndexError):
            break
        if last:
            speeds.append(math.hypot(h["X"] - last[0], h["Y"] - last[1]) / (now - last[2]))
            slips.append(math.hypot(r["X"] - h["X"] - 216, r["Y"] + 120 - h["Y"]))
        last = (h["X"], h["Y"], now)
        if not shot and len(slips) > 250:
            subprocess.run(["/usr/sbin/screencapture", "-x", "-R200,120,900,640", str(OUT / "ride.png")], check=True)
            shot, last = True, None
        time.sleep(0.008)
    rider.wait(timeout=20)
    host.wait(timeout=20)
    slips.sort()
    typical, worst = slips[len(slips) // 2], slips[int(len(slips) * 0.95)]
    ok("pet stays on a dragged window", worst <= 12 and slips[-1] <= 30,
       f"slip: typical {typical:.0f}, 95% under {worst:.0f}, most {slips[-1]:.0f} points, at up to {max(speeds):.0f} points a second")
    print("     processor use while riding:", json.loads((OUT / "cpu-ride.json").read_text())["cpu_percent"], "%")
    ok("the app in front never changed", front() == before)
    print(sum(results), "of", len(results), "passed")


main()
