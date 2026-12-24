"""The menu bar icon on Mac, or the taskbar icon on Windows."""
import sys
from typing import TYPE_CHECKING

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPixmap, QPolygonF
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from petapp.features.focus import Focus
from petapp.features.nudges import KINDS

if TYPE_CHECKING:
    from petapp.app import App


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


WHY_HIDDEN = {"full screen": "Hidden while an app fills the screen", "app": "Hidden while this app is in front"}


class Tray(QSystemTrayIcon):
    def __init__(self, app: "App") -> None:
        super().__init__(tray_icon())
        self.app, self.menu = app, QMenu()
        self.why = self.menu.addAction("")
        self.why.setEnabled(False)
        self.menu.addAction("Open your pets", app.open_pets)
        self.menu.addAction("Add a pet", app.open_add)
        self.menu.addAction("Community", app.open_community)
        self.menu.addAction("Twitch", app.open_stream)
        self.menu.addSeparator()
        self.focus_line = self.menu.addAction("", lambda: app.focus_items()[0].action())
        self.menu.addAction("Focus timer", app.open_focus)
        self.menu.addAction("Alarms", app.open_alarms)
        self.reminders = self.menu.addMenu("Reminders")
        for kind, (name, _sign, _minutes) in KINDS.items():
            line = self.reminders.addAction(name)
            line.setCheckable(True)
            line.setChecked(kind in app.desk.nudges.on)
            line.triggered.connect(lambda on, kind=kind: app.switch_nudge(kind, on))
        self.reminders.aboutToShow.connect(self.show_reminders)
        self.menu.addSeparator()
        self.hide_line = self.menu.addAction("", app.hide_or_show)
        self.quiet_line = self.menu.addAction("Stay quiet while I work")
        self.quiet_line.setCheckable(True)
        self.quiet_line.triggered.connect(app.switch_quiet)
        self.menu.addSeparator()
        self.menu.addAction("Settings", app.open_settings)
        self.menu.addAction("Quit", app.quit)
        self.menu.aboutToShow.connect(lambda: self.show_focus(app.desk.focus))
        self.setContextMenu(self.menu)
        if sys.platform != "darwin":              # on Windows a plain click opens the app
            self.activated.connect(lambda why: app.open_pets() if why == self.ActivationReason.Trigger else None)

    def show_reminders(self) -> None:
        for line, kind in zip(self.reminders.actions(), KINDS):
            line.setChecked(kind in self.app.desk.nudges.on)

    def show_focus(self, focus: Focus) -> None:
        self.focus_line.setText("Stop focus" if focus.running else f"Start {focus.minutes} min focus")
        self.setToolTip("AnyPets")

    def show_state(self, any_out: bool, hidden: str, quiet: bool) -> None:
        self.why.setText(WHY_HIDDEN.get(hidden, ""))
        self.why.setVisible(hidden in WHY_HIDDEN and any_out)
        self.hide_line.setText(f"{'Show' if hidden == 'asked' else 'Hide'} all pets ({self.app.keys.text})")
        self.hide_line.setEnabled(any_out and hidden in ("", "asked"))
        self.quiet_line.setChecked(quiet)
