"""The printed matchbox a pet lives in. Printed things look the same in light and dark mode."""
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QEasingCurve, QPointF, QRectF, QSize, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QImage, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QAbstractButton

from petapp.platform import system
from petapp.ui import theme
from petapp.ui.focus_window import POSES
from petapp.pets.labels import INK

WIDE, HIGH, RISE = 150, 214, 34      # a closed box, and how far an open one stands out of its sleeve
CARD, CARD_DARK, STRIKE = "#D9C39A", "#B99F72", "#4D3530"
BLANK = ("#ECEAE6", "#5D5A55", "#ECEAE6")
Art = Callable[[QPainter, QRectF], None]


def still(file: Path, pose: str = "idle", tall: int = 260) -> QImage:
    """One pose out of big.webp, trimmed, small enough to keep."""
    strip = QImage(str(file))
    if strip.isNull():
        return strip
    w = strip.width() // len(POSES)
    one = strip.copy(POSES.index(pose) * w, 0, w, strip.height())
    return one.scaled(QSize(tall, tall), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)


def picture(image: QImage) -> Art:
    """Draws a still with its feet at the bottom of the space."""
    def draw(p: QPainter, room: QRectF) -> None:
        if not image.isNull():
            k = min(room.width() / image.width(), room.height() / image.height())
            w, h = image.width() * k, image.height() * k
            p.drawImage(QRectF(room.center().x() - w / 2, room.bottom() - h, w, h), image)
    return draw


def lines_of(text: str, wide: float, big: int = 23) -> tuple[list[str], QFont]:
    """The name in capitals, on one line or two, as large as fits."""
    words = text.upper().split() or [""]
    for size in range(big, 9, -1):
        f = theme.label_font(size)
        width = QFontMetricsF(f).horizontalAdvance
        if width(" ".join(words)) <= wide:
            return [" ".join(words)], f
        cuts = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
        fitting = [c for c in cuts if max(map(width, c)) <= wide]
        if fitting:
            return list(min(fitting, key=lambda c: abs(width(c[0]) - width(c[1])))), f
    return [QFontMetricsF(f).elidedText(" ".join(words), Qt.TextElideMode.ElideRight, wide)], f


def stamp(p: QPainter, text: str, x: float, y: float) -> None:
    """A rubber stamp, slightly crooked. x and y are its top left corner."""
    f = theme.label_font(17)
    m = QFontMetricsF(f)
    box = QRectF(0, 0, m.horizontalAdvance(text.upper()) + 16, 27)
    p.save()
    p.translate(x, y)
    p.rotate(-5)
    p.setPen(QPen(QColor("#A32A1E"), 2.5))
    p.setBrush(QColor(theme.PAPER))
    p.drawRect(box)
    p.setFont(f)
    p.drawText(box, Qt.AlignmentFlag.AlignCenter, text.upper())
    p.restore()


def draw_sleeve(p: QPainter, name: str, ink: tuple[str, str, str], shape: str, art: Art | None, left: str = "", right: str = "1 pet") -> None:
    """The printed cover, from (0, 0) to (WIDE, HIGH)."""
    paper, print_, back = (QColor(c) for c in ink)
    edge = QPen(QColor(theme.INK), 2.5)
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    whole = QPainterPath()
    whole.addRoundedRect(QRectF(1.25, 1.25, WIDE - 2.5, HIGH - 2.5), 2, 2)
    p.fillPath(whole, paper)
    p.fillRect(QRectF(2, HIGH - 16, WIDE - 4, 14), QColor(STRIKE))
    p.setPen(QPen(QColor(theme.INK), 2))
    p.drawLine(QPointF(2, HIGH - 17), QPointF(WIDE - 2, HIGH - 17))
    p.strokePath(whole, edge)
    p.setPen(QPen(print_, 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.SquareCap, Qt.PenJoinStyle.MiterJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRect(QRectF(11.5, 11.5, WIDE - 23, HIGH - 36))
    if art is None:
        f = theme.font(14, QFont.Weight.DemiBold)
        p.setFont(f)
        p.drawText(QRectF(22, 20, WIDE - 44, HIGH - 54), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, name)
        return
    f = theme.font(11, QFont.Weight.DemiBold, digits=True)
    p.setFont(f)
    p.drawText(QRectF(18, 16, WIDE - 36, 14), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, left)
    p.drawText(QRectF(18, 16, WIDE - 36, 14), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, right)
    spot = QRectF(WIDE / 2 - 52, 33, 104, 104)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(back)
    if shape == "circle":
        p.drawEllipse(spot)
    elif shape == "arch":
        arch = QPainterPath()
        arch.addEllipse(spot)
        arch.addRect(spot.adjusted(0, 52, 0, 0))
        arch.setFillRule(Qt.FillRule.WindingFill)
        p.drawPath(arch.simplified())
    else:
        p.drawRoundedRect(spot, 4, 4)
    art(p, QRectF(16, 29, WIDE - 32, 106))
    lines, f = lines_of(name, WIDE - 32)
    p.setFont(f)
    p.setPen(print_)
    m = QFontMetricsF(f)
    step = m.capHeight() + 5
    y = 164.5 + m.capHeight() / 2 - step * (len(lines) - 1) / 2
    for text in lines:
        p.drawText(QPointF((WIDE - m.horizontalAdvance(text)) / 2, y), text)
        y += step


def draw_tray(p: QPainter) -> None:
    """The inner box, seen above the sleeve when it's open. Its top left corner is (7, 2)."""
    p.setPen(QPen(QColor(theme.INK), 2))
    p.setBrush(QColor(CARD))
    p.drawRoundedRect(QRectF(8, 3, WIDE - 16, HIGH - 16), 2, 2)
    p.fillRect(QRectF(16, 11, WIDE - 32, HIGH - 24), QColor(CARD_DARK))


class Box(QAbstractButton):
    """One pet on the shelf. Slides open when the pet is out."""

    def __init__(self, name: str, ink: tuple[str, str, str], shape: str, file: Path | None, left: str = "", note: str = "") -> None:
        super().__init__()
        self.name, self.ink, self.shape, self.file, self.left, self.note = name, ink, shape, file, left, note
        self.art: Art | None = None
        self.open_by = 0.0                         # 0 closed, 1 open
        self.setFixedSize(WIDE + 8, HIGH + RISE + 14)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.slide = QVariantAnimation(self, valueChanged=self.set_open)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.is_out = False
        self.describe()

    def describe(self) -> None:
        self.setAccessibleName(f"{self.name}, {self.note}" if self.note else self.name)
        self.setAccessibleDescription("On your desktop" if self.is_out else "In its box" if self.file else "")

    def set_open(self, by: float) -> None:
        self.open_by = by
        self.update()

    def slide_to(self, by: float, ms: int) -> None:
        self.slide.stop()
        if system.reduce_motion() or not self.isVisible() or ms == 0:
            self.set_open(by)
            return
        curve = QEasingCurve(QEasingCurve.Type.BezierSpline)
        curve.addCubicBezierSegment(QPointF(0.3, 0.9), QPointF(0.3, 1), QPointF(1, 1))
        self.slide.setEasingCurve(curve)
        self.slide.setDuration(ms)
        self.slide.setStartValue(float(self.open_by))
        self.slide.setEndValue(float(by))
        self.slide.start()

    def set_out(self, out: bool) -> None:
        if out != self.is_out:
            self.is_out = out
            self.describe()
            self.slide_to(1.0 if out else 0.0, 450)

    def enterEvent(self, e) -> None:
        if self.file and not self.is_out:
            self.slide_to(0.35, 180)
        super().enterEvent(e)

    def leaveEvent(self, e) -> None:
        if not self.is_out:
            self.slide_to(0.0, 180)
        super().leaveEvent(e)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(4, RISE + 4)
        if self.open_by > 0:
            p.save()
            p.translate(0, -RISE * self.open_by)
            draw_tray(p)
            p.restore()
        if self.file and self.art is None:         # pictures are only read once they're looked at
            self.art = picture(still(self.file))
        p.save()
        draw_sleeve(p, self.name, self.ink, self.shape, self.art, self.left)
        p.restore()
        if self.note:
            stamp(p, self.note, 46, HIGH - 19)
        if self.hasFocus():
            p.setPen(QPen(QColor(theme.colours()["link"]), 2.5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(QRectF(-2.5, -2.5, WIDE + 5, HIGH + 5), 4, 4)


def ink_of(name: str) -> tuple[str, str, str]:
    return INK.get(name, INK["teal"])
