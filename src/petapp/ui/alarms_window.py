"""The list of alarms. Every change is saved at once."""
from datetime import datetime
from typing import TYPE_CHECKING

from PySide6.QtCore import QEvent, Qt, QTime
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea, QSizePolicy, QTimeEdit, QVBoxLayout, QWidget

from petapp.features.alarms import MOST, Alarm
from petapp.features.messages import LONGEST
from petapp.ui import theme
from petapp.ui.controls import Switch, row

if TYPE_CHECKING:
    from petapp.app import App

DAYS = (("Once", "once"), ("Every day", "daily"), ("Weekdays", "weekdays"), ("Weekends", "weekends"))
EMPTY = "No alarms yet. Add one, and a pet tells you when it's time, even if every pet is in its box."


class Line(QWidget):
    """One alarm."""

    def __init__(self, page: "AlarmsWindow", alarm: Alarm) -> None:
        super().__init__()
        self.page, self.alarm = page, alarm
        self.time = QTimeEdit(QTime.fromString(alarm.at, "HH:mm"), font=theme.font(14, digits=True))
        self.time.setAccessibleName("Time")
        self.text = QLineEdit(alarm.text, font=theme.font(14), placeholderText="What it's for", maxLength=LONGEST - 12)
        self.text.setAccessibleName("What it's for")
        self.text.setCursorPosition(0)            # show how it starts, not how it ends
        self.days = QComboBox(font=theme.font(14))
        self.days.setAccessibleName("Which days")
        for name, days in DAYS:
            self.days.addItem(name, days)
        self.days.setCurrentIndex(self.days.findData(alarm.days))
        self.on = Switch(f"Alarm at {alarm.at}", alarm.on, self.switched)
        self.gone = QPushButton("Remove", objectName="filter", font=theme.font(14), clicked=lambda: page.remove(self))
        line = QHBoxLayout(self)
        line.setContentsMargins(0, 4, 0, 4)
        line.setSpacing(12)
        line.addWidget(self.time)
        line.addWidget(self.text, 1)
        for w in (self.days, self.gone, self.on):
            line.addWidget(w)
        self.time.timeChanged.connect(lambda t: self.changed(at=t.toString("HH:mm")))
        self.days.activated.connect(lambda _: self.changed(days=self.days.currentData()))
        self.text.editingFinished.connect(lambda: self.changed(text=self.text.text().strip()))

    def changed(self, **new: str) -> None:
        if all(getattr(self.alarm, k) == v for k, v in new.items()):
            return
        for k, v in new.items():
            setattr(self.alarm, k, v)
        if "text" not in new:                     # another time or day means you want it
            self.alarm.on, self.alarm.due = True, ""
            self.alarm.set_next(datetime.now())
        self.on.setChecked(self.alarm.on)
        self.on.setAccessibleName(f"Alarm at {self.alarm.at}")
        self.page.app.save()

    def switched(self, on: bool) -> None:
        self.alarm.on, self.alarm.due = on, ""
        if on:
            self.alarm.set_next(datetime.now())
        self.page.app.save()


class AlarmsWindow(QWidget):
    def __init__(self, app: "App") -> None:
        super().__init__()
        self.app, self.lines = app, []
        self.setObjectName("page")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setWindowTitle("Alarms")
        self.setMinimumSize(560, 300)
        self.resize(620, 400)
        page = QVBoxLayout(self)
        page.setContentsMargins(36, 24, 36, 24)
        page.setSpacing(0)
        self.empty = QLabel(EMPTY, objectName="hint", font=theme.font(14), wordWrap=True)
        page.addWidget(self.empty)
        inside = QWidget(objectName="form")
        self.column = QVBoxLayout(inside)
        self.column.setContentsMargins(0, 0, 4, 0)
        self.column.setSpacing(0)
        self.column.addStretch()
        self.scroll = QScrollArea(widgetResizable=True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setWidget(inside)
        page.addWidget(self.scroll, 1)
        page.addSpacing(12)
        self.sound = Switch("Play a sound", app.desk.alarms.sound, self.switch_sound)
        self.more = QPushButton("Add an alarm", objectName="main", font=theme.font(14, QFont.Weight.DemiBold), clicked=self.add)
        bottom = QHBoxLayout()
        bottom.addWidget(self.more)
        bottom.addStretch()
        sound = row("Play a sound", self.sound)
        sound.word.setWordWrap(False)
        sound.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        bottom.addWidget(sound)
        page.addLayout(bottom)
        for keys in (QKeySequence(QKeySequence.StandardKey.Close), QKeySequence("Esc")):
            QShortcut(keys, self, self.close)
        self.setStyleSheet(theme.sheet())
        self.refresh()

    def refresh(self) -> None:
        """Also after one has rung, since a one-time alarm switches itself off."""
        alarms = self.app.desk.alarms.list
        if [x.alarm for x in self.lines] != alarms or any(x.alarm is not a for x, a in zip(self.lines, alarms)):
            for x in self.lines:
                x.setParent(None)
                x.deleteLater()
            self.lines = [Line(self, a) for a in alarms]
            for n, x in enumerate(self.lines):
                self.column.insertWidget(n, x)
        for x in self.lines:
            x.on.setChecked(x.alarm.on)
        self.empty.setVisible(not alarms)
        self.scroll.setVisible(bool(alarms))
        self.more.setEnabled(len(alarms) < MOST)

    def add(self) -> None:
        now = datetime.now()
        alarm = Alarm(at=f"{(now.hour + 1) % 24:02}:00")
        alarm.set_next(now)
        self.app.desk.alarms.list.append(alarm)
        self.refresh()
        self.lines[-1].text.setFocus()
        self.app.save()

    def remove(self, line: Line) -> None:
        self.app.desk.alarms.list = [a for a in self.app.desk.alarms.list if a is not line.alarm]
        self.refresh()
        self.app.save()

    def switch_sound(self, on: bool) -> None:
        self.app.desk.alarms.sound = on
        self.app.save()

    def changeEvent(self, e) -> None:
        if e.type() == QEvent.Type.ThemeChange:
            self.setStyleSheet(theme.sheet())
        super().changeEvent(e)
