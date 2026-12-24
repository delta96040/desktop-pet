"""Switches, sliders and rows for the settings windows, and a pet that moves beside them."""
from collections.abc import Callable

from PySide6.QtCore import QEvent, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QKeySequence, QPainter, QPen, QPixmap, QShortcut
from PySide6.QtWidgets import QAbstractButton, QGridLayout, QHBoxLayout, QLabel, QScrollArea, QSlider, QVBoxLayout, QWidget

from petapp.engine.clips import Player
from petapp.pets.loader import PetFiles
from petapp.platform import system
from petapp.ui import theme


class Switch(QAbstractButton):
    def __init__(self, name: str, on: bool = False, changed: Callable[[bool], None] | None = None) -> None:
        super().__init__(checkable=True, checked=on)
        self.setFixedSize(44, 28)
        self.setAccessibleName(name)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        if changed:
            self.clicked.connect(changed)

    def paintEvent(self, _event) -> None:
        p, c = QPainter(self), theme.colours()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.isEnabled():
            p.setOpacity(0.45)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(theme.RED if self.isChecked() else c["off"]))
        p.drawRoundedRect(QRectF(3, 3, 38, 22), 11, 11)
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(QRectF(21 if self.isChecked() else 5, 5, 18, 18))
        if self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(c["link"]), 2))
            p.drawRoundedRect(QRectF(1, 1, 42, 26), 13, 13)


class Slider(QSlider):
    """Doesn't change by accident when you scroll past it."""

    def __init__(self) -> None:
        super().__init__(Qt.Orientation.Horizontal)
        self.setRange(0, 100)
        self.setPageStep(10)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def wheelEvent(self, e) -> None:
        e.ignore()


def row(text: str, *controls: QWidget, bold: bool = False) -> QWidget:
    """A line of text with its control on the right."""
    w = QWidget()
    line = QHBoxLayout(w)
    line.setContentsMargins(0, 0, 0, 0)
    line.setSpacing(12)
    w.word = QLabel(text, font=theme.font(14, QFont.Weight.DemiBold if bold else QFont.Weight.Normal),
                    wordWrap=True, textFormat=Qt.TextFormat.PlainText)
    line.addWidget(w.word, 1)
    for c in controls:
        line.addWidget(c)
    w.setMinimumHeight(36)
    return w


def slider_row(name: str, low: str, high: str, moved: Callable[[], None], bold: bool = True) -> tuple[QWidget, Slider]:
    w, s = QWidget(), Slider()
    grid = QGridLayout(w)
    grid.setContentsMargins(0, 7, 0, 8)
    grid.setHorizontalSpacing(16)
    grid.setVerticalSpacing(0)
    grid.setColumnMinimumWidth(0, 88)
    grid.setColumnStretch(1, 1)
    grid.setColumnStretch(2, 1)
    grid.addWidget(QLabel(name, font=theme.font(14, QFont.Weight.DemiBold if bold else QFont.Weight.Normal)), 0, 0)
    grid.addWidget(s, 0, 1, 1, 2)
    grid.addWidget(QLabel(low, objectName="hint", font=theme.font(13)), 1, 1)
    grid.addWidget(QLabel(high, objectName="hint", font=theme.font(13)), 1, 2, alignment=Qt.AlignmentFlag.AlignRight)
    s.setAccessibleName(f"{name}, from {low} to {high}")
    s.valueChanged.connect(lambda _: moved())
    return w, s


class Stage(QWidget):
    """A pet, moving, on the plain side panel."""

    def __init__(self, zoom: float = 1.55) -> None:
        super().__init__()
        self.zoom, self.size_by = zoom, 1.0
        self.pet: PetFiles | None = None
        self.sheet, self.player, self.move_name = QPixmap(), None, "idle"
        self.setMinimumSize(220, 200)
        self.clock = QTimer(self, singleShot=True, timeout=self.beat)

    def show_pet(self, pet: PetFiles) -> None:
        if pet != self.pet:
            self.pet, self.sheet, self.player = pet, QPixmap(str(pet.sheet)), Player(pet.clips)
            self.act(self.move_name)

    def act(self, move: str, size_by: float | None = None) -> None:
        self.move_name = move
        if size_by:
            self.size_by = size_by
        if self.player:
            self.player.play(move)
            self.go()
        self.update()

    def go(self) -> None:
        if self.isVisible() and not system.reduce_motion():
            self.clock.start(max(20, round(self.player.due * 1000)))

    def beat(self) -> None:
        self.player.advance(self.player.due)
        self.update()
        self.go()

    def showEvent(self, _event) -> None:
        if self.player:
            self.go()

    def hideEvent(self, _event) -> None:
        self.clock.stop()

    def paintEvent(self, _event) -> None:
        if not self.pet:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        (w, h), c, n, idle = self.pet.cell, self.player.clip, self.player.picture, self.pet.clips["idle"]
        k = min(self.pet.points * self.zoom * self.size_by, (self.width() - 8) / w,
                (self.height() - 14) / (max(idle.ground - idle.top, c.ground - c.top)))
        at = QRectF((self.width() - w * k) / 2, self.height() - 10 - c.ground * k, w * k, h * k)
        p.drawPixmap(at, self.sheet, QRectF(n % self.pet.columns * w, n // self.pet.columns * h, w, h))


class TwoSides(QWidget):
    """A settings window: controls on the left, and a pet that shows what they do on the right."""

    def __init__(self, title: str, wide: int, high: int) -> None:
        super().__init__()
        self.setObjectName("page")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setWindowTitle(title)
        self.setMinimumSize(720, 480)
        self.resize(wide, high)
        self.form = QWidget(objectName="form")
        self.column = QVBoxLayout(self.form)
        self.column.setContentsMargins(36, 24, 36, 24)
        self.column.setSpacing(0)
        self.scroll = QScrollArea(widgetResizable=True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setWidget(self.form)
        side = QWidget(objectName="side")
        side.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        side.setFixedWidth(300)
        self.stage = Stage()
        self.word = QLabel(objectName="sideword", font=theme.font(14), wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        self.word.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self.word.setMinimumHeight(78)
        right = QVBoxLayout(side)
        right.setContentsMargins(24, 24, 24, 24)
        right.setSpacing(12)
        right.addWidget(self.stage, 1)
        right.addWidget(self.word)
        both = QHBoxLayout(self)
        both.setContentsMargins(0, 0, 0, 0)
        both.setSpacing(0)
        both.addWidget(self.scroll, 1)
        both.addWidget(side)
        for keys in (QKeySequence(QKeySequence.StandardKey.Close), QKeySequence("Esc")):
            QShortcut(keys, self, self.close)
        self.setStyleSheet(theme.sheet())

    def heading(self, text: str, hint: str = "") -> None:
        self.column.addSpacing(18)
        self.column.addWidget(QLabel(text, font=theme.font(14, QFont.Weight.DemiBold)))
        if hint:
            self.column.addSpacing(3)
            self.column.addWidget(QLabel(hint, objectName="hint", font=theme.font(13), wordWrap=True))
        self.column.addSpacing(4)

    def changeEvent(self, e) -> None:
        if e.type() == QEvent.Type.ThemeChange:
            self.setStyleSheet(theme.sheet())
        super().changeEvent(e)


