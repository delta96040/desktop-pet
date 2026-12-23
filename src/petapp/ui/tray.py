"""The menu bar icon on Mac, or the taskbar icon on Windows."""
import sys
from collections.abc import Callable

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPixmap, QPolygonF
from PySide6.QtWidgets import QMenu, QSystemTrayIcon


def cat_face() -> QPainterPath:
    """A cat's head on an 18 by 18 grid, with holes for eyes."""
    head = QPainterPath()
    head.addEllipse(QRectF(1.6, 4.6, 14.8, 11.6))
    ears = QPainterPath()
    ears.addPolygon(QPolygonF([QPointF(2.2, 9.4), QPointF(2.9, 1.4), QPointF(8.4, 5.4), QPointF(2.2, 9.4)]))
    ears.addPolygon(QPolygonF([QPointF(15.8, 9.4), QPointF(15.1, 1.4), QPointF(9.6, 5.4), QPointF(15.8, 9.4)]))
    eyes = QPainterPath()
    eyes.addEllipse(QRectF(4.9, 8.7, 2.3, 3.2))
    eyes.addEllipse(QRectF(10.8, 8.7, 2.3, 3.2))
    return head.united(ears).subtracted(eyes)


def tray_icon(mac: bool = sys.platform == "darwin") -> QIcon:
    """Mac recolours a plain shape to suit the menu bar. Windows shows it on a matchbox red square."""
    icon = QIcon()
    for size, scale in ((18, 1), (36, 2)) if mac else ((16, 1), (24, 1), (32, 1), (48, 1)):
        pic = QPixmap(size, size)
        pic.fill(Qt.GlobalColor.transparent)
        p = QPainter(pic)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.scale(size / 18, size / 18)
        p.setPen(Qt.PenStyle.NoPen)
        if not mac:
            p.setBrush(QColor("#CF3A2B"))
            p.drawRoundedRect(QRectF(0, 0, 18, 18), 2, 2)
            p.translate(2.2, 2.2)
            p.scale(0.755, 0.755)
        p.setBrush(QColor("black" if mac else "#FBF1DC"))
        p.drawPath(cat_face())
        p.end()
        pic.setDevicePixelRatio(scale)
        icon.addPixmap(pic)
    icon.setIsMask(mac)
    return icon


class Tray(QSystemTrayIcon):
    def __init__(self, pet_name: str, toggle: Callable[[], None], quit_app: Callable[[], None]) -> None:
        super().__init__(tray_icon())
        self.setToolTip("Desktop pets")
        self.pet_name, self.menu = pet_name, QMenu()
        self.out = self.menu.addAction("", toggle)
        self.menu.addSeparator()
        self.menu.addAction("Quit", quit_app)
        self.setContextMenu(self.menu)

    def show_state(self, is_out: bool) -> None:
        self.out.setText(f"Send {self.pet_name} home" if is_out else f"Bring {self.pet_name} out")
