"""Draws the match that burns down during a focus session."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from petapp.ui.theme import INK, RED, WOOD


def _flame(tall: float, inner: bool) -> QPainterPath:
    """On a 20 by 30 grid, standing on y = 29."""
    p = QPainterPath()
    if inner:
        p.moveTo(10, 13)
        p.cubicTo(11, 17, 14, 18, 14, 22)
        p.cubicTo(14, 27.3, 6, 27.3, 6, 22)
        p.cubicTo(6, 18, 9, 17, 10, 13)
    else:
        p.moveTo(10, 1)
        p.cubicTo(12, 8, 19, 12, 18, 20)
        p.cubicTo(17.5, 26, 14, 29, 10, 29)
        p.cubicTo(6, 29, 2, 26, 2, 20)
        p.cubicTo(2, 14, 8, 10, 10, 1)
    return p


def draw_match(p: QPainter, box: QRectF, left: float, lit: bool, ash: str, flicker: bool = False, k: float = 1.0) -> None:
    """left runs from 1 (new) to 0 (burnt out). k is the size: 1 on a sign, 2 in the Focus window."""
    mid, ink = box.center().y(), QPen(QColor(INK), 1.5 * k)
    tip = 17 * k
    wood = max(0.0, left) * (box.width() - (8 * k if lit else tip))
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    if lit and wood < box.width():
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(ash))
        p.drawRoundedRect(QRectF(box.x() + wood, mid - 1.5 * k, box.width() - wood, 3 * k), 1.5 * k, 1.5 * k)
    if wood > 1:
        p.setPen(ink)
        p.setBrush(QColor(WOOD))
        p.drawRect(QRectF(box.x() + 0.75 * k, mid - 3.5 * k, wood, 7 * k))
    if lit:
        p.translate(box.x() + wood, mid - 20 * k)
        p.scale(k, k)
        p.translate(-10 + 2, 0)
        if flicker:
            p.translate(10, 29)
            p.scale(0.93, 1.06)
            p.translate(-10, -29)
        p.setPen(QPen(QColor(INK), 1.5))
        p.setBrush(QColor("#F28A2E"))
        p.drawPath(_flame(30, False))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#FFE08A"))
        p.drawPath(_flame(30, True))
    else:
        p.setPen(ink)
        p.setBrush(QColor(RED))
        p.drawEllipse(QRectF(box.x() + wood - 2 * k, mid - 6.5 * k, tip, 13 * k))
    p.restore()


def draw_mark(p: QPainter, box: QRectF, mark: str) -> None:
    """A tick or a cross. The shape says it, not only the colour."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    good = mark == "tick"
    p.setPen(QPen(QColor("#2C6B3F" if good else "#A32A1E"), 2.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    at = lambda x, y: QPointF(box.x() + box.width() * x, box.y() + box.height() * y)
    for a, b in ((((.12, .55), (.4, .82)), ((.4, .82), (.9, .2))) if good else (((.18, .18), (.82, .82)), ((.82, .18), (.18, .82)))):
        p.drawLine(at(*a), at(*b))
    p.restore()


def draw_cup(p: QPainter, x: float, ground: float) -> None:
    """The drink a pet brings at the break. x is its left side."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    from PySide6.QtGui import QLinearGradient
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor("#B8301F"), 3.4))
    p.drawEllipse(QRectF(x + 13.5, ground - 16, 9, 9))
    glaze = QLinearGradient(x, 0, x + 18, 0)
    for at, colour in ((0, "#E2604F"), (0.3, "#EE8273"), (0.7, "#CF3A2B"), (1, "#A62B1E")):
        glaze.setColorAt(at, QColor(colour))
    cup = QPainterPath()
    cup.moveTo(x, ground - 19)
    cup.lineTo(x + 18, ground - 19)
    cup.cubicTo(x + 18, ground - 5, x + 16, ground - 0.5, x + 12, ground - 0.5)
    cup.lineTo(x + 6, ground - 0.5)
    cup.cubicTo(x + 2, ground - 0.5, x, ground - 5, x, ground - 19)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(glaze)
    p.drawPath(cup)
    p.setBrush(QColor("#F3A195"))
    p.drawEllipse(QRectF(x, ground - 21.5, 18, 5))
    p.setBrush(QColor("#6B3F22"))
    p.drawEllipse(QRectF(x + 1.8, ground - 20.7, 14.4, 3.4))
    p.restore()
