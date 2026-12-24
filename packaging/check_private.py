"""Stops a build that names the home folder of whoever made it. usage: check_private.py dist/AnyPets.app"""
import sys
from pathlib import Path

from PyInstaller.archive.readers import CArchiveReader

home, app, found = Path.home().name.lower().encode(), Path(sys.argv[1]), []
needles = (b"/users/" + home, b"/home/" + home, b"\\users\\" + home)
named = lambda data: any(n in data.lower() for n in needles)
for f in app.rglob("*"):
    if f.is_file() and not f.is_symlink() and named(f.read_bytes()):
        found.append(str(f.relative_to(app)))
read = 0
for name in ("AnyPets", "pet"):
    program = CArchiveReader(str(app / "Contents/MacOS" / name))
    modules = program.open_embedded_archive("PYZ.pyz")
    for m in modules.toc:
        read += 1
        if named(modules.extract(m, raw=True) or b""):
            found.append(f"{name}: {m}")
    found += [f"{name}: {t}" for t in program.toc if t != "PYZ.pyz" and named(program.extract(t) or b"")]
if found or read < 100:
    sys.exit("The build names your home folder, or couldn't be read:\n  " + "\n  ".join(found))
print(f"No home folder named in {read} modules or any file.")
