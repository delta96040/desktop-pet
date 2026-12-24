"""One pet's settings: personality, sounds, and the things it says. Everything takes effect at once."""
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget

from petapp.engine.nature import Nature, sentence
from petapp.pets.natures import LONGEST, MOST
from petapp.ui import theme
from petapp.ui.controls import Switch, TwoSides, row, slider_row

if TYPE_CHECKING:
    from petapp.app import App

SLIDERS = (("Energy", "Sleepy", "Bouncy"), ("Curiosity", "Stays put", "Explores"), ("Chattiness", "Silent", "Talkative"),
           ("Clinginess", "Own space", "Follows you"), ("Mischief", "Polite", "Cheeky"), ("Speed", "Slow", "Quick"),
           ("Size", "Small", "Large"))


class NatureWindow(TwoSides):
    def __init__(self, app: "App") -> None:
        super().__init__("", 860, 560)
        self.app, self.pet_id, self.filling = app, "", False
        self.sliders = {}
        for name, low, high in SLIDERS:
            line, self.sliders[name.lower()] = slider_row(name, low, high, self.moved)
            self.column.addWidget(line)
        self.sounds = Switch("Sounds", changed=lambda on: self.app.set_sounds(self.pet_id, on))
        edit = QPushButton("Edit", font=theme.font(14, QFont.Weight.DemiBold), clicked=self.edit_lines)
        self.says = row("", edit)
        self.reset = QPushButton(font=theme.font(14, QFont.Weight.DemiBold), clicked=self.start_over)
        self.column.addSpacing(8)
        self.column.addWidget(row("Sounds", self.sounds))
        self.column.addSpacing(4)
        self.column.addWidget(self.says)
        self.column.addSpacing(14)
        self.column.addWidget(self.reset, alignment=Qt.AlignmentFlag.AlignLeft)
        self.column.addStretch()
        self.later = QTimer(self, singleShot=True, interval=600, timeout=app.save)     # not on every step of a slider

    def show_pet(self, pet_id: str) -> None:
        self.pet_id, entry = pet_id, self.app.library.entries[pet_id]
        self.setWindowTitle(f"{entry.name}'s settings")
        self.says.word.setText(f"Things {entry.name} says")
        self.reset.setText(f"Reset {entry.name}")
        self.sounds.setChecked(self.app.kept.get(pet_id, {}).get("sounds") is True)
        self.stage.show_pet(entry.pet)
        self.fill(self.app.nature_of(pet_id))

    def fill(self, nature: Nature) -> None:
        self.filling = True
        for name, value in nature.as_dict().items():
            self.sliders[name].setValue(value)
        self.filling = False
        self.show_nature(nature)

    def moved(self) -> None:
        if self.filling:
            return
        nature = Nature(**{name: s.value() for name, s in self.sliders.items()})
        self.app.set_nature(self.pet_id, nature)
        self.show_nature(nature)
        self.later.start()

    def show_nature(self, n: Nature) -> None:
        e = n.energy
        self.stage.act("sleep" if e < 25 else "idle" if e < 60 else "walk" if e < 85 else "happy", n.scale)
        self.word.setText(sentence(self.app.library.entries[self.pet_id].name, n))
        self.reset.setEnabled(n != self.app.base_nature(self.pet_id))

    def start_over(self) -> None:
        nature = self.app.base_nature(self.pet_id)
        self.app.set_nature(self.pet_id, nature)
        self.fill(nature)
        self.app.save()

    def edit_lines(self) -> None:
        LinesDialog(self.app, self.pet_id, self).exec()


class LinesDialog(QDialog):
    def __init__(self, app: "App", pet_id: str, parent: QWidget) -> None:
        super().__init__(parent)
        name = app.library.entries[pet_id].name
        self.app, self.pet_id = app, pet_id
        self.setWindowTitle(f"Things {name} says")
        self.resize(440, 340)
        self.text = QPlainTextEdit("\n".join(app.lines_of(pet_id)), font=theme.font(14), tabChangesFocus=True)
        self.text.setAccessibleName(self.windowTitle())
        save = QPushButton("Save", objectName="main", font=theme.font(14, QFont.Weight.DemiBold), clicked=self.save, default=True)
        back = QPushButton("Use the originals", font=theme.font(14, QFont.Weight.DemiBold), clicked=self.originals)
        column, buttons = QVBoxLayout(self), QHBoxLayout()
        column.setContentsMargins(24, 20, 24, 20)
        column.setSpacing(10)
        column.addWidget(QLabel(f"One on each line, up to {MOST} lines of {LONGEST} letters. How often it speaks is set by Chattiness.",
                                objectName="hint", font=theme.font(13), wordWrap=True))
        column.addWidget(self.text, 1)
        buttons.setSpacing(10)
        buttons.addWidget(save)
        buttons.addWidget(back)
        buttons.addStretch()
        column.addLayout(buttons)
        self.setStyleSheet(theme.sheet())

    def save(self) -> None:
        self.app.set_lines(self.pet_id, [x.strip() for x in self.text.toPlainText().splitlines() if x.strip()][:MOST])
        self.accept()

    def originals(self) -> None:
        self.app.set_lines(self.pet_id, None)
        self.accept()
