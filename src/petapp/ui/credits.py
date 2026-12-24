"""Who made what: our pets, the user's own, and the parts the app is built from."""
from html import escape

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QLabel, QScrollArea, QVBoxLayout, QWidget

from petapp import __version__
from petapp.pets.labels import ORIGINS
from petapp.pets.library import Library
from petapp.ui import theme

BUILT = (("Python", "Python Software Foundation licence"), ("Qt and PySide6", "The Qt Company, LGPL 3"),
         ("Pillow", "Jeffrey A. Clark and contributors, MIT-CMU licence"), ("PyObjC", "Ronald Oussoren and contributors, MIT licence"),
         ("platformdirs", "The platformdirs developers, MIT licence"), ("PyInstaller", "The PyInstaller developers, GPL with an exception for apps"))


def text(library: Library) -> str:
    c, out = theme.colours(), []

    def part(title: str, lines: list[tuple[str, str]], intro: str = "") -> None:
        out.append(f"<p style='margin:18px 0 4px 0'><b>{title}</b></p>")
        if intro:
            out.append(f"<p style='margin:0 0 4px 0;color:{c['second']}'>{intro}</p>")
        out.extend(f"<p style='margin:3px 0'>{escape(a)}<br><span style='color:{c['second']}'>{escape(b)}</span></p>" for a, b in lines)
    out.append(f"<p style='margin:18px 0 4px 0'><b>AnyPets {__version__}</b></p><p style='margin:0;color:{c['second']}'>Free and open source, "
               "under the MIT licence.</p>")
    ours = [e for e in library.entries.values() if e.pet and not e.own]
    part("The pets that came with the app", [(e.name, ORIGINS[e.pet.number]) for e in ours if e.pet.number in ORIGINS],
         f"All {len(ours)} are our own designs, shared under CC BY 4.0. These six are our take on characters that are free to use:")
    yours = [(e.name, f"By {e.pet.artist}" if e.pet.artist else "Artist not known") for e in library.entries.values() if e.pet and e.own]
    if yours:
        part("The pets you added", yours)
    part("Built with", list(BUILT))
    return "".join(out)


class CreditsDialog(QDialog):
    def __init__(self, library: Library, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Who made what")
        self.resize(480, 520)
        words = QLabel(text(library), font=theme.font(14), wordWrap=True, textFormat=Qt.TextFormat.RichText, objectName="form")
        words.setContentsMargins(28, 8, 28, 24)
        words.setAlignment(Qt.AlignmentFlag.AlignTop)
        words.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        scroll = QScrollArea(widgetResizable=True)
        scroll.setWidget(words)
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.addWidget(scroll)
        self.setStyleSheet(theme.sheet())
