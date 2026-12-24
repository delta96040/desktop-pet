"""Checks the packaged app and its `pet` command together, in about 10 seconds.

usage: live_command.py <app program> <pet program>
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

app, pet = sys.argv[1:3]
data = tempfile.mkdtemp()
Path(data, "settings.json").write_text(json.dumps({"version": 2, "quiet": {"on": False}, "pets": {"tabby": {"out": True}}}))
env, good = {**os.environ, "PETAPP_DATA": data}, []


def check(name: str, passed: bool, detail: object = "") -> None:
    good.append(passed)
    print("PASS" if passed else "FAIL", name, detail, flush=True)


def call(*args: str) -> tuple[int, str, float]:
    began = time.monotonic()
    r = subprocess.run([pet, *args], env=env, capture_output=True, text=True, timeout=30)
    return r.returncode, r.stderr.strip(), time.monotonic() - began


code, said, _ = call("say", "hello")
check("says so when the app is closed", code == 1 and "isn't open" in said, said)
running = subprocess.Popen([app], env=env)
time.sleep(5)
code, said, took = call("say", "Tea is ready")
check("a pet can be told something", code == 0, f"{said} {took:.2f} s")
quick = [sys.executable, "-c", "raise SystemExit(3)"]
code, said, _ = call("run", "--", *quick)
check("a failing command keeps its result", code == 3 and not said, said)
second = subprocess.run([app], env=env, timeout=20)
check("opening the app twice leaves one", second.returncode == 0 and running.poll() is None)
running.terminate()
running.wait(5)
sys.exit(0 if all(good) and len(good) == 4 else 1)
