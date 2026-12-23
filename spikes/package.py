"""Throwaway: package the floating pet as an app, on Mac or Windows."""
import os
from pathlib import Path

import PyInstaller.__main__

here = Path(__file__).resolve().parent
PyInstaller.__main__.run([
    str(here / "floating_pet.py"), "--name", "PetTest", "--onedir", "--windowed", "--noconfirm", "--clean",
    "--log-level", "WARN", "--add-data", f"{here / 'tabby.png'}{os.pathsep}.",
    "--distpath", str(here / "dist"), "--workpath", str(here / "build"), "--specpath", str(here / "build"),
    *(f"--exclude-module={m}" for m in ("tkinter", "PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick")),
])
