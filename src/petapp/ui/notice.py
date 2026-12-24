"""What happened, and what to do about it. Used when something is empty, missing or wrong."""
from collections.abc import Callable

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from petapp.ui import theme


class Still(QWidget):
    """A pet, or only its shadow when it isn't there."""

    def __init__(self, image: QImage, ghost: bool = False) -> None:
        super().__init__()
        self.image, self.ghost = image, ghost
        self.setFixedSize(110, 104)
        self.shade: tuple[str, QImage] | None = None

    def paintEvent(self, _event) -> None:
        if self.image.isNull():
            return
        p, im = QPainter(self), self.image
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if self.ghost:
            colour = theme.colours()["line"]
            if not self.shade or self.shade[0] != colour:
                flat = im.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
                q = QPainter(flat)
                q.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
                q.fillRect(flat.rect(), QColor(colour))
                q.end()
                self.shade = colour, flat
            im = self.shade[1]
        k = min(self.width() / im.width(), self.height() / im.height())
        p.drawImage(QRectF(0, self.height() - im.height() * k, im.width() * k, im.height() * k), im)


class Notice(QWidget):
    def __init__(self, image: QImage, title: str, text: str, buttons: list[tuple[str, Callable[[], None]]], ghost: bool = False) -> None:
        super().__init__()
        self.title = QLabel(title, font=theme.font(17, QFont.Weight.DemiBold), wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        self.text = QLabel(text, objectName="hint", font=theme.font(14), wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        self.text.setMaximumWidth(460)
        column, row = QVBoxLayout(self), QHBoxLayout()
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(8)
        column.addWidget(Still(image, ghost))
        column.addSpacing(8)
        column.addWidget(self.title)
        column.addWidget(self.text)
        column.addSpacing(8)
        self.buttons = []
        for i, (label, do) in enumerate(buttons):
            b = QPushButton(label, objectName="" if i else "main", font=theme.font(14, QFont.Weight.DemiBold))
            b.clicked.connect(lambda _=False, do=do: do())
            row.addWidget(b)
            self.buttons.append(b)
        row.addStretch()
        column.addLayout(row)
        column.addStretch()
