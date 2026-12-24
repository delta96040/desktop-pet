"""The Focus window: how long, a clock, and a match that burns down beside your pet."""
import time
from collections.abc import Callable

from PySide6.QtCore import QEvent, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QKeySequence, QPainter, QShortcut
from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from petapp import paths
from petapp.features.focus import LENGTHS, Focus, clock
from petapp.ui import theme
from petapp.ui.match import draw_match

POSES = ("idle", "sit", "happy", "sleep")     # the order in big.webp


class Match(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.left, self.lit = 1.0, False
        self.setFixedHeight(64)

    def set(self, left: float, lit: bool) -> None:
        if (left, lit) != (self.left, self.lit):
            self.left, self.lit = left, lit
            self.update()

    def paintEvent(self, _event) -> None:
        draw_match(QPainter(self), QRectF(0, 0, self.width() - 8, self.height() + 12), self.left, self.lit,
                   theme.colours()["ash"], k=2.0)


class Portrait(QWidget):
    """A large picture of a pet, on the plain side panel."""

    def __init__(self) -> None:
        super().__init__()
        self.pet, self.pose, self.image = "", "idle", QImage()
        self.setMinimumWidth(260)

    def set(self, pet: str, pose: str) -> None:
        if pet != self.pet:
            self.image = QImage(str(paths.resources() / "pets" / pet / "big.webp"))
        if (pet, pose) != (self.pet, self.pose):
            self.pet, self.pose = pet, pose
            self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(theme.colours()["side"]))
        if self.image.isNull():
            return
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        w, h = self.image.width() / len(POSES), self.image.height()
        k = min((self.width() - 48) / w, (self.height() - 64) / h, 0.5)      # 0.5: sharp on a Retina screen
        at = QRectF((self.width() - w * k) / 2, (self.height() - h * k) / 2, w * k, h * k)
        p.drawImage(at, self.image, QRectF(POSES.index(self.pose) * w, 0, w, h))


class FocusWindow(QWidget):
    def __init__(self, focus: Focus, portrait: Callable[[], tuple[str, str]], start: Callable[[int], None],
                 stop: Callable[[], None]) -> None:
        super().__init__()
        self.setObjectName("page")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setWindowTitle("Focus")
        self.setMinimumSize(620, 360)
        self.resize(760, 380)
        self.focus, self.who, self.start, self.stop = focus, portrait, start, stop
        self.was_running, self.note = False, ""

        self.lengths, row = QButtonGroup(self), QHBoxLayout()
        row.setSpacing(4)
        for m in LENGTHS:
            b = QPushButton(f"{m} min", checkable=True)
            b.setFont(theme.font(14))
            self.lengths.addButton(b, m)
            row.addWidget(b)
        row.addStretch()
        self.lengths.button(focus.minutes).setChecked(True)
        self.lengths.idClicked.connect(self.pick)
        self.clock = QLabel(font=theme.font(64, QFont.Weight.Medium, digits=True))
        self.clock.setAccessibleName("Time left")
        self.match = Match()
        self.say = QLabel(objectName="hint", font=theme.font(14), wordWrap=True)
        self.go = QPushButton(objectName="main", font=theme.font(14, QFont.Weight.DemiBold), clicked=self.press)
        self.picture = Portrait()

        left = QVBoxLayout()
        left.setContentsMargins(40, 32, 40, 32)
        left.setSpacing(8)
        left.addLayout(row)
        left.addSpacing(8)
        left.addWidget(self.clock)
        left.addWidget(self.match)
        left.addWidget(self.say)
        left.addStretch()
        left.addWidget(self.go, alignment=Qt.AlignmentFlag.AlignLeft)
        both = QHBoxLayout(self)
        both.setContentsMargins(0, 0, 0, 0)
        both.setSpacing(0)
        both.addLayout(left, 9)
        both.addWidget(self.picture, 5)
        for keys in (QKeySequence.StandardKey.Close, "Esc"):
            QShortcut(QKeySequence(keys), self, self.close)
        self.go.setFocus()
        self.setStyleSheet(theme.sheet())
        self.refresh()

    def pick(self, minutes: int) -> None:
        self.focus.minutes, self.note = minutes, ""
        self.refresh()

    def press(self) -> None:
        if self.focus.running:
            self.stop()
            self.note = "Stopped. Start again when you like."
        else:
            self.start(self.lengths.checkedId())
        self.refresh()

    def refresh(self) -> None:
        f, now, (pet, name) = self.focus, time.time(), self.who()
        if f.running:
            self.note, text, pose = "", "Messages wait until the end.", "sit"
        else:
            if self.was_running and f.past and f.past[-1].get("whole"):
                self.note = f"Done. That was {f.minutes} minutes. Take a break."
            done = self.note.startswith("Done")
            text = self.note or f"{name} will sit with you until the match burns out."
            pose = "happy" if done else "idle"
        self.was_running = f.running
        self.clock.setText(clock(f.left(now)) if f.running else f"{f.minutes}:00")
        self.match.set(f.burnt(now), f.running)
        self.say.setText(text)
        self.go.setText("Stop" if f.running else "Start")
        self.lengths.button(f.minutes).setChecked(True)
        for b in self.lengths.buttons():
            b.setEnabled(not f.running)
        self.picture.set(pet, pose)

    def changeEvent(self, e) -> None:
        if e.type() == QEvent.Type.ThemeChange:   # light and dark can change while it's open
            self.setStyleSheet(theme.sheet())
        super().changeEvent(e)
