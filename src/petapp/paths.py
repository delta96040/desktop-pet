"""The only file that knows where things live."""
import hashlib
import os
import sys
import tempfile
from pathlib import Path

from platformdirs import user_data_dir

NAME, OLD_NAME = "AnyPets", "petapp"      # the old one was used until 24 December 2026


def resources() -> Path:
    """Read-only files that ship with the app."""
    packed = getattr(sys, "_MEIPASS", None)
    return Path(packed) / "resources" if packed else Path(__file__).resolve().parent / "resources"


def user_data() -> Path:
    """The user's own files. PETAPP_DATA points tests somewhere harmless."""
    if place := os.environ.get("PETAPP_DATA"):
        folder = Path(place)
    else:
        folder, old = (Path(user_data_dir(n, appauthor=False)) for n in (NAME, OLD_NAME))
        if old.is_dir() and not folder.exists():
            try:
                old.rename(folder)                # pets and settings from before the app had its name
            except OSError:
                pass                              # in use, so start afresh and leave the old ones alone
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def channel() -> str:
    """Where the `pet` command and the app meet: a private file on Mac, a named pipe on Windows."""
    place = str(user_data() / "pet.sock")
    if sys.platform != "win32" and len(place.encode()) < 100:     # Mac allows 103
        return place
    short = "anypets-" + hashlib.sha256(place.encode()).hexdigest()[:16]
    return short if sys.platform == "win32" else str(Path(tempfile.gettempdir()) / short)
