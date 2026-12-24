"""Saves small JSON files safely: write beside, swap in, keep one backup."""
import json
import os
from pathlib import Path

VERSION = 2


def load(path: Path) -> dict:
    """The saved data, or the backup if the file is damaged, or nothing."""
    for p in (path, path.with_suffix(".bak")):
        try:
            data = json.loads(p.read_text("utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and data.get("version") in (1, VERSION):
            return upgrade(data)
    return {}


def upgrade(data: dict) -> dict:
    """Version 1 knew only the tabby, and only in settings.json."""
    if data["version"] == 1 and "pets" not in data:
        tabby = {k: data[k] for k in ("x", "y", "out", "level") if k in data}
        return {"version": VERSION, "pets": {"tabby": tabby} if tabby.get("out") else {}}    # nothing out: start afresh
    return data


def save(path: Path, data: dict) -> None:
    fresh = path.with_suffix(".tmp")
    with open(fresh, "w", encoding="utf-8") as f:
        json.dump({**data, "version": VERSION}, f, indent=1)
        f.flush()
        os.fsync(f.fileno())
    if path.exists():
        os.replace(path, path.with_suffix(".bak"))
    os.replace(fresh, path)
