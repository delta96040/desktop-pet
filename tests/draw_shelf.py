"""Draws the Pets and Add windows to pictures, without showing them. usage: draw_shelf.py folder"""
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
os.environ["PETAPP_DATA"] = tempfile.mkdtemp()
import make_packs as make
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from petapp.app import App
from petapp.ui.add_window import AddWindow
from petapp.ui.pets_window import PetsWindow

out, tmp = Path(sys.argv[1]), Path(tempfile.mkdtemp())
qt = QApplication([])
app = App()


def snap(w, name):
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)      # laid out like a real window, but never seen
    w.show()
    for _ in range(20):
        qt.processEvents()
        time.sleep(0.01)
    w.grab().save(str(out / f"{name}.png"))


def load(w, path):
    w.open(path)
    end = time.monotonic() + 15
    while time.monotonic() < end and (w.path != path or not (w.go.isEnabled() or hasattr(w.inside, "title"))):
        qt.processEvents()
        time.sleep(0.01)


frog = make.shimeji(tmp / "crazy_frog.zip")
hero = make.sheet(tmp / "hero.png")
broken = tmp / "frog-pack.zip"
broken.write_bytes(frog.read_bytes()[:9000])
for scheme, n in ((Qt.ColorScheme.Light, "light"), (Qt.ColorScheme.Dark, "dark")):
    qt.styleHints().setColorScheme(scheme)
    add = AddWindow(app.library, lambda _: None)
    snap(add, f"drop-{n}")
    if n == "light":
        load(add, frog)
        snap(add, f"form-{n}")
        add.scroll.verticalScrollBar().setValue(9999)
        snap(add, f"form-low-{n}")
        add.artist.setText("Our own test drawing")
        add.finish()
        load(add, hero)
        snap(add, f"sheet-{n}")
        add.scroll.verticalScrollBar().setValue(9999)
        snap(add, f"sheet-low-{n}")
        add.start_over()
    load(add, broken)
    snap(add, f"broken-{n}")
    app.out = {"tabby": None}
    pets = PetsWindow(app, lambda _: None)
    snap(pets, f"pets-{n}")
    app.out = {}
    pets.filters.buttons()[1].click()
    snap(pets, f"empty-{n}")
