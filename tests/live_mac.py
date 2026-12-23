"""Runs the real app for about 25 seconds and measures it. Not part of the normal tests.

usage: live_mac.py <picture folder> [app command]
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import AppKit
import Quartz

OUT = Path(sys.argv[1])
ROOT = Path(__file__).resolve().parent.parent
APP = sys.argv[2:] or [sys.executable, "-m", "petapp"]


def mine(pid: int) -> list[dict]:
    found = Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionOnScreenOnly, 0)
    return [w for w in found if w["kCGWindowOwnerPID"] == pid]


def seconds_used(pid: int) -> float:
    t = subprocess.check_output(["/bin/ps", "-o", "time=", "-p", str(pid)], text=True).strip()
    m, s = t.rsplit(":", 1)
    return int(m.split(":")[-1]) * 60 + float(s)


def run(level: str, data: Path) -> subprocess.Popen:
    data.mkdir()
    (data / "settings.json").write_text(json.dumps({"version": 2, "quiet": {"on": False}, "pets": {"tabby": {
        "out": True, "level": level, "x": 300 if level == "Calm" else 900, "y": 300}}}))
    return subprocess.Popen(APP, env={**os.environ, "PYTHONPATH": str(ROOT / "src"), "PETAPP_DATA": str(data)})


with tempfile.TemporaryDirectory() as tmp:
    front = AppKit.NSWorkspace.sharedWorkspace().frontmostApplication().processIdentifier()
    apps = {lv: run(lv, Path(tmp) / lv) for lv in ("Calm", "Playful")}
    try:
        time.sleep(5)
        used, began = {lv: seconds_used(p.pid) for lv, p in apps.items()}, time.time()
        for n in range(4):
            for lv, p in apps.items():
                w = next(w for w in mine(p.pid) if w["kCGWindowBounds"]["Height"] > 100)
                b = w["kCGWindowBounds"]
                print(lv, n, "window at", int(b["X"]), int(b["Y"]), "bottom", int(b["Y"] + b["Height"]))
                subprocess.run(["/usr/sbin/screencapture", "-x", "-o", f"-l{w['kCGWindowNumber']}", str(OUT / f"{lv}{n}.png")])
            time.sleep(4.5)
        for lv, p in apps.items():
            icon = [w for w in mine(p.pid) if w["kCGWindowBounds"]["Height"] < 50]
            if icon:
                subprocess.run(["/usr/sbin/screencapture", "-x", "-o", f"-l{icon[0]['kCGWindowNumber']}", str(OUT / "icon.png")])
            cpu = 100 * (seconds_used(p.pid) - used[lv]) / (time.time() - began)
            mb = int(subprocess.check_output(["/bin/ps", "-o", "rss=", "-p", str(p.pid)])) / 1024
            print(f"{lv}: {cpu:.1f}% of one core, {mb:.0f} MB, icon {'yes' if icon else 'not found'}, running {p.poll() is None}")
        now = AppKit.NSWorkspace.sharedWorkspace().frontmostApplication().processIdentifier()
        print("app in front unchanged:", now == front)
    finally:
        for p in apps.values():
            p.terminate()
            p.wait(5)
