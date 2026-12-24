"""Draws our windows and signs to pictures, without showing them. usage: draw_screens.py out.png"""
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
os.environ["PETAPP_DATA"] = tempfile.mkdtemp()
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication

from petapp import paths
from petapp.engine.pet import Pet
from petapp.engine.world import Rect, World
from petapp.features.focus import Focus
from petapp.pets.loader import load_pet
from petapp.ui.focus_window import FocusWindow
from petapp.ui.pet_window import PetWindow
from petapp.ui.sign import Show, Sign

qt = QApplication([])
page = QImage(3160, 2560, QImage.Format.Format_ARGB32_Premultiplied)
page.setDevicePixelRatio(2)
page.fill(QColor("#5F7F86"))
p = QPainter(page)
for i, scheme in enumerate((Qt.ColorScheme.Light, Qt.ColorScheme.Dark)):
    qt.styleHints().setColorScheme(scheme)
    for j, running in enumerate((False, True)):
        f = Focus()
        if running:
            f.start(25, "tabby", time.time() - 560)
        w = FocusWindow(f, lambda: (paths.resources() / "pets/tabby/big.webp", "Tabby"), lambda m: None, lambda: None)
        w.ensurePolished()
        p.drawPixmap(20 + i * 780, 20 + j * 400, w.grab())
files = load_pet(paths.resources() / "pets/tabby", "tabby")
shows = [(Show("make build finished in 41 seconds", "tick"), ""), (Show("npm test failed after 2 minutes", "cross"), ""),
         (Show("Time to stretch?", button="Not today"), ""), (Show("15:40", match=0.63), "focus"), (Show("Break time. Five minutes."), "break")]
for i, (show, mood) in enumerate(shows):
    pet = Pet(files.clips, World([Rect(0, 0, 9000, 1000)]), 150, 999, files.half, tall=files.tall)
    for n in range(40):
        pet.tick(0.05, n / 20)
    pet.set_mood(mood or "listening")
    pet.tick(0.1, 3)
    w = PetWindow(files, pet, lambda: None, lambda _: None)
    s = Sign(lambda _b: None)
    s.what = show
    s.setFixedSize(round(s.layout_parts()[-1]), 47)
    x, y = 40 + i % 3 * 340, 950 + i // 3 * 170
    p.drawPixmap(x, y, w.grab())
    s.tail = 34 + 0.0
    p.drawPixmap(QPoint(x + w.width() // 2 - 34, y - 14 + (10 if mood == "focus" else 0)), s.grab())
p.end()
page.save(sys.argv[1])
