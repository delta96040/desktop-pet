"""Installs, updates and removes the Windows version for real. Only for a test computer.

usage: live_install.py <setup program>
"""
import os
import subprocess
import sys
import tempfile
import time
import winreg
from pathlib import Path

setup, good = sys.argv[1], []
home = Path(os.environ["LOCALAPPDATA"])
app, data = home / "Programs/AnyPets", home / "AnyPets"
CLASSES, RUN = r"Software\Classes", r"Software\Microsoft\Windows\CurrentVersion\Run"


def check(name: str, passed: bool, detail: object = "") -> None:
    good.append(bool(passed))
    print("PASS" if passed else "FAIL", name, detail, flush=True)


def value(key: str, name: str = "") -> str | None:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as k:
            return winreg.QueryValueEx(k, name)[0]
    except OSError:
        return None


def install(*extra: str) -> int:
    log = Path(tempfile.gettempdir(), "setup.log")
    code = subprocess.run([setup, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/LOG={log}", *extra], timeout=120).returncode
    if code:
        print(log.read_text("utf-8", "replace")[-3000:])
    return code


path_before = value("Environment", "Path") or ""
code = install("/TASKS=command")
check("installs without questions", code == 0 and (app / "AnyPets.exe").exists(), code)
check("in the Start menu", Path(os.environ["APPDATA"], "Microsoft/Windows/Start Menu/Programs/AnyPets.lnk").exists())
opens = value(CLASSES + r"\AnyPets.petpack\shell\open\command")
check("opens .petpack files", value(CLASSES + r"\.petpack") == "AnyPets.petpack" and opens == f'"{app}\\AnyPets.exe" "%1"', opens)
check("adds the pet command", (value("Environment", "Path") or "").lower().split(";").count(str(app).lower()) == 1)

running = subprocess.Popen([app / "AnyPets.exe"])
time.sleep(6)
check("starts from there", running.poll() is None and data.is_dir())
mine = data / "pets/own-test"
mine.mkdir(parents=True)
(mine / "note.txt").write_text("mine")
(app / "_internal/old.txt").write_text("from the old version")
code = install("/TASKS=command", "/FORCECLOSEAPPLICATIONS")
check("updates while it is open", code == 0 and running.poll() is not None and not (app / "_internal/old.txt").exists(), code)
check("the command isn't added twice", (value("Environment", "Path") or "").lower().split(";").count(str(app).lower()) == 1)
check("an update keeps the user's pets", (mine / "note.txt").read_text() == "mine")

with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN) as k:         # as if "Start with Windows" were on
    winreg.SetValueEx(k, "AnyPets", 0, winreg.REG_SZ, f'"{app}\\AnyPets.exe"')
subprocess.run([app / "unins000.exe", "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], timeout=60)
end = time.monotonic() + 40
while (app / "AnyPets.exe").exists() or (app / "unins000.exe").exists():
    if time.monotonic() > end:
        break
    time.sleep(0.5)
time.sleep(2)
check("removes itself", not (app / "AnyPets.exe").exists(), list(app.glob("*")) if app.exists() else "")
check("and what it registered", value(CLASSES + r"\.petpack") is None and value(RUN, "AnyPets") is None)
path_after = value("Environment", "Path") or ""
check("and its place in Path, nothing else", path_after.strip(";") == path_before.strip(";"), (path_before, path_after))
check("but never the user's pets", (mine / "note.txt").exists())
sys.exit(0 if all(good) and len(good) == 12 else 1)
