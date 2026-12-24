"""The paper sign above a pet. One line: a message, or the match and clock of a focus session."""
import math
from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from petapp.engine.world import Rect
from petapp.platform import system
from petapp.ui import theme
from petapp.ui.match import draw_mark, draw_match

PAD, GAP, HIGH, TAIL, EDGE = 13.0, 10.0, 38.0, 9.0, 2.0
MATCH = 118.0
AIR = 6.0                # between the tail and the pet


@dataclass(frozen=True)
class Show:
    text: str
    mark: str = ""
    button: str = ""
    match: float | None = None     # how much of the match is left, for focus
    flicker: bool = False


class Sign(QWidget):
    def __init__(self, clicked: Callable[[bool], None]) -> None:
        """clicked(True) when the button was pressed, clicked(False) for the rest of the sign."""
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
                         | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.NoDropShadowWindowHint
                         | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clicked, self.what, self.tail = clicked, Show(""), 34.0
        self.bold = theme.font(14, QFont.Weight.DemiBold, digits=True)
        self.link = theme.font(14, QFont.Weight.DemiBold)
        self.link.setUnderline(True)

    def show_this(self, what: Show) -> None:
        if what == self.what and self.isVisible():
            return
        self.what = what
        wide = math.ceil(self.layout_parts()[-1])
        if wide != self.width():
            self.setFixedSize(wide, math.ceil(HIGH + TAIL))
        self.setAccessibleName(what.text)
        if not self.isVisible():
            self.show()
            system.float_on_top(int(self.winId()))
        self.update()

    def layout_parts(self) -> tuple[float, float, float, float]:
        """Where the text and the button start, and the whole width."""
        w, x = self.what, PAD + EDGE
        wide = QFontMetricsF(self.bold).horizontalAdvance
        x += MATCH + GAP if w.match is not None else 16 + GAP if w.mark else 0
        text = x
        x += wide("00:00" if w.match is not None else w.text)
        button = x + GAP
        if w.button:
            x = button + QFontMetricsF(self.link).horizontalAdvance(w.button)
        return text, button, x, x + PAD + EDGE

    def follow(self, x: float, top: float, half: float, screen: Rect) -> None:
        """Sit above the pet's head, or beside it when there's no room above."""
        w, h = self.width(), self.height()
        left, y = x - 34, top - h - AIR
        if y < screen.y:
            y = max(screen.y + 4, top + 4)
            left = x + half + 12 if x + half + 12 + w <= screen.right else x - half - 12 - w
            tail = -1.0                           # beside it, so no tail
        else:
            left = min(max(left, screen.x + 4), screen.right - w - 4)
            tail = min(max(x - left, 16.0), w - 16.0)
        if tail != self.tail:
            self.tail = tail
            self.update()
        self.move(round(left), round(y))

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        paper = QPainterPath()
        paper.addRect(QRectF(EDGE / 2, EDGE / 2, self.width() - EDGE, HIGH - EDGE))
        if self.tail > 0:
            tip = QPainterPath()
            low = HIGH - EDGE / 2
            tip.moveTo(self.tail - 8, low - 1)
            tip.lineTo(self.tail, low + TAIL - 2)
            tip.lineTo(self.tail + 8, low - 1)
            tip.closeSubpath()
            paper = paper.united(tip)
        p.setPen(QPen(QColor(theme.INK), EDGE, Qt.PenStyle.SolidLine, Qt.PenCapStyle.SquareCap, Qt.PenJoinStyle.MiterJoin))
        p.setBrush(QColor(theme.PAPER))
        p.drawPath(paper)
        w, (text, button, _, _) = self.what, self.layout_parts()
        if w.match is not None:
            draw_match(p, QRectF(PAD + EDGE, 0, MATCH, HIGH + 6), w.match, True, "#4B4540", w.flicker)
        elif w.mark:
            draw_mark(p, QRectF(PAD + EDGE, HIGH / 2 - 8, 16, 16), w.mark)
        base = HIGH / 2 + QFontMetricsF(self.bold).capHeight() / 2
        p.setFont(self.bold)
        p.setPen(QColor(theme.INK))
        p.drawText(QPointF(text, base), w.text)
        if w.button:
            p.setFont(self.link)
            p.setPen(QColor(theme.INK_LINK))
            p.drawText(QPointF(button, base), w.button)

    def mousePressEvent(self, e) -> None:
        e.accept()

    def mouseReleaseEvent(self, e) -> None:
        if e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked(bool(self.what.button) and e.position().x() >= self.layout_parts()[1] - GAP / 2)
