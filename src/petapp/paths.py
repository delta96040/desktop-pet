"""The only file that knows where things live."""
import hashlib
import os
import sys
import tempfile
from pathlib import Path

from platformdirs import user_data_dir

NAME = "petapp"  # working name, until the real one is chosen


def resources() -> Path:
    """Read-only files that ship with the app."""
    packed = getattr(sys, "_MEIPASS", None)
    return Path(packed) / "resources" if packed else Path(__file__).resolve().parent / "resources"


def user_data() -> Path:
    """The user's own files. PETAPP_DATA points tests somewhere harmless."""
    folder = Path(os.environ.get("PETAPP_DATA") or user_data_dir(NAME, appauthor=False))
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def channel() -> str:
    """Where the `pet` command and the app meet: a private file on Mac, a named pipe on Windows."""
    place = str(user_data() / "pet.sock")
    if sys.platform != "win32" and len(place.encode()) < 100:     # Mac allows 103
        return place
    short = "petapp-" + hashlib.sha256(place.encode()).hexdigest()[:16]
    return short if sys.platform == "win32" else str(Path(tempfile.gettempdir()) / short)
