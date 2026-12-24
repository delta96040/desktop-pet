"""The first launch: pick a pet, then three short tips."""
from typing import TYPE_CHECKING

from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QStackedWidget, QVBoxLayout, QWidget

from petapp.platform import system
from petapp.ui import theme
from petapp.ui.box import Box, ink_of
from petapp.ui.controls import Stage

if TYPE_CHECKING:
    from petapp.app import App

SIX = ("tabby", "shiba", "star-witch", "slime", "bolt", "frog")


class WelcomeWindow(QWidget):
    def __init__(self, app: "App") -> None:
        super().__init__()
        self.app, self.chosen = app, ""
        self.setObjectName("page")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setWindowTitle("Welcome")
        self.setFixedSize(1060, 440)
        self.pages = QStackedWidget()
        self.pages.addWidget(self.make_boxes())
        self.pages.addWidget(self.make_tips())
        page = QVBoxLayout(self)
        page.setContentsMargins(0, 0, 0, 0)
        page.addWidget(self.pages)
        self.next = QTimer(self, singleShot=True, timeout=self.show_tips)
        QShortcut(QKeySequence(QKeySequence.StandardKey.Close), self, self.close)
        self.setStyleSheet(theme.sheet())

    def make_boxes(self) -> QWidget:
        w, line = QWidget(), QHBoxLayout()
        column = QVBoxLayout(w)
        column.setContentsMargins(40, 34, 40, 30)
        column.setSpacing(6)
        column.addWidget(QLabel("Pick your first pet", font=theme.font(24, QFont.Weight.DemiBold)))
        column.addWidget(QLabel("You can bring out more later, or add your own.", objectName="hint", font=theme.font(15)))
        column.addSpacing(6)
        line.setSpacing(6)
        self.boxes = {}
        for pet_id in SIX:
            e = self.app.library.entries[pet_id]
            b = Box(e.name, ink_of(e.pet.ink), e.pet.shape, e.folder / "big.webp", f"No. {e.pet.number}")
            b.clicked.connect(lambda _=False, i=pet_id: self.pick(i))
            self.boxes[pet_id] = b
            line.addWidget(b)
        line.addStretch()
        column.addLayout(line)
        column.addStretch()
        return w

    def make_tips(self) -> QWidget:
        w, buttons = QWidget(), QHBoxLayout()
        self.title = QLabel(font=theme.font(24, QFont.Weight.DemiBold))
        self.stage = Stage(1.9)
        self.stage.setFixedSize(300, 320)
        both = QHBoxLayout(w)
        both.setContentsMargins(40, 34, 40, 30)
        both.setSpacing(40)
        both.addWidget(self.stage)
        column = QVBoxLayout()
        column.setSpacing(2)
        column.addWidget(self.title)
        self.tips = []
        for _ in range(3):
            top, under = QLabel(font=theme.font(16, QFont.Weight.DemiBold)), QLabel(objectName="hint", font=theme.font(14))
            column.addSpacing(16)
            column.addWidget(top)
            column.addWidget(under)
            self.tips.append((top, under))
        done = QPushButton("Done", objectName="main", font=theme.font(14, QFont.Weight.DemiBold), clicked=self.close)
        another = QPushButton("Pick another", font=theme.font(14, QFont.Weight.DemiBold), clicked=self.go_back)
        buttons.setSpacing(10)
        buttons.addWidget(done)
        buttons.addWidget(another)
        self.anyway = QPushButton("Show it anyway", font=theme.font(14, QFont.Weight.DemiBold), clicked=self.show_anyway)
        buttons.addWidget(self.anyway)
        buttons.addStretch()
        column.addSpacing(24)
        column.addLayout(buttons)
        column.addStretch()
        both.addLayout(column, 1)
        return w

    def pick(self, pet_id: str) -> None:
        if self.chosen:
            return
        self.chosen = pet_id
        self.boxes[pet_id].set_out(True)
        if pet_id not in self.app.out:
            self.app.toggle(pet_id)
        self.next.start(0 if system.reduce_motion() else 650)

    def show_tips(self) -> None:
        e = self.app.library.entries[self.chosen]
        hiding = self.app.verdict.hidden == "full screen"
        self.title.setText(f"{e.name} is hiding" if hiding else f"{e.name} is out")
        self.anyway.setVisible(hiding)
        texts = (("An app is filling your screen", "Pets keep out of its way, and come back when you leave full screen.") if hiding else
                 ("Drag to pick it up", "Let go while moving to throw it."),
                 ("Right-click for its menu", "Focus timer, personality and sending it home."),
                 (f"Press {self.app.keys.text} to hide every pet", "Works from any app."))
        for (top, under), (a, b) in zip(self.tips, texts):
            top.setText(a)
            under.setText(b)
        self.stage.show_pet(e.pet)
        self.stage.act("happy")
        self.pages.setCurrentIndex(1)

    def show_anyway(self) -> None:
        self.app.show_over_full_screen()
        self.show_tips()

    def refresh(self) -> None:
        """The pets are drawn another way now."""
        for pet_id, b in self.boxes.items():
            b.file, b.art = self.app.library.entries[pet_id].folder / "big.webp", None
            b.update()
        if self.chosen:
            self.stage.show_pet(self.app.library.entries[self.chosen].pet)

    def go_back(self) -> None:
        if self.chosen in self.app.out:
            self.app.send_home(self.chosen)
        self.boxes[self.chosen].set_out(False)
        self.chosen = ""
        self.pages.setCurrentIndex(0)

    def changeEvent(self, e) -> None:
        if e.type() == QEvent.Type.ThemeChange:
            self.setStyleSheet(theme.sheet())
        super().changeEvent(e)
