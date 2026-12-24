"""Settings for the whole app. Staying quiet comes first."""
import sys
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QComboBox, QDialog, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from petapp.engine.nature import lean
from petapp.features.nudges import EVERY, KINDS
from petapp.platform import system
from petapp.platform.base import Keys
from petapp.ui import theme
from petapp.ui.controls import Switch, TwoSides, row, slider_row
from petapp.ui.credits import CreditsDialog

if TYPE_CHECKING:
    from petapp.app import App

QUIET = "Sits still while you type, and leaves when something fills the screen."
LIVELY = "Lively everywhere, all the time. The hide shortcut still works."
CHOICES = (1, 2, 3, 5, 10)
JUMPS = (("Off", "off"), ("One at a time", "one"), ("All together", "all"))


class SettingsWindow(TwoSides):
    def __init__(self, app: "App") -> None:
        super().__init__("Settings", 860, 720)
        self.app = app
        rules = app.quiet.rules
        self.quiet = Switch("Stay quiet while I work", changed=app.switch_quiet)
        self.full = Switch("Hide in full-screen apps and games", changed=lambda on: self.rule("full_screen", on))
        self.typing = Switch("Settle down while I type", changed=lambda on: self.rule("typing", on))
        self.apps = row("", self.button("Edit", self.edit_apps, "Choose the apps pets stay hidden in"))
        self.column.addWidget(row("Stay quiet while I work", self.quiet, bold=True))
        self.sub = QWidget()
        inside = QVBoxLayout(self.sub)
        inside.setContentsMargins(20, 0, 0, 0)
        inside.setSpacing(0)
        for w in (row("Hide in full-screen apps and games", self.full), row("Settle down while I type", self.typing), self.apps):
            inside.addWidget(w)
        self.column.addWidget(self.sub)

        self.heading("Your pets")
        self.look = QComboBox(font=theme.font(14))
        self.look.setAccessibleName("Look of our pets")
        for name, style in (("Drawn", "drawn"), ("Toy", "toy")):
            self.look.addItem(name, style)
        self.look.activated.connect(lambda _: app.set_look(self.look.currentData()))
        self.column.addWidget(row("Look of our pets", self.look))
        self.later = QTimer(self, singleShot=True, interval=600, timeout=app.save)     # not on every step of the slider
        line, self.size_by = slider_row("Size of every pet", "Small", "Large", self.sized, bold=False)
        self.column.addWidget(line)
        self.most = QComboBox(font=theme.font(14))
        self.most.setAccessibleName("Different pets out at once")
        self.most.activated.connect(lambda _: app.set_max_out(int(self.most.currentText())))
        self.column.addWidget(row("Different pets out at once", self.most))
        self.jumps = QComboBox(font=theme.font(14))
        self.jumps.setAccessibleName("Jump when I press a key")
        for name, how in JUMPS:
            self.jumps.addItem(name, how)
        self.jumps.activated.connect(lambda _: app.set_jumps(self.jumps.currentData()))
        self.column.addWidget(row("Jump when I press a key", self.jumps))
        self.multiply = Switch("Pets copy themselves", changed=app.set_multiply)
        self.column.addWidget(row("Pets copy themselves", self.multiply))

        self.heading("Reminders", "They wait until you pause. Ignore two in a row and they stop for the day.")
        self.nudges, self.every = {}, {}
        for kind, (name, _sign, _minutes) in KINDS.items():
            self.nudges[kind] = Switch(name, changed=lambda on, kind=kind: app.switch_nudge(kind, on))
            often = self.every[kind] = QComboBox(font=theme.font(14))
            often.setAccessibleName(f"{name}: how often")
            for n in EVERY:
                often.addItem(f"Every {n} min", n)
            often.activated.connect(lambda _, kind=kind, often=often: app.set_every(kind, often.currentData()))
            self.column.addWidget(row(name, often, self.nudges[kind]))
        self.column.addWidget(row("Alarms", self.button("Edit", app.open_alarms, "Set alarms")))

        self.heading("Everyday")
        self.keys = KeysButton(app)
        self.column.addWidget(row("Hide every pet, from any app", self.keys))
        self.login = Switch("Open at login" if sys.platform == "darwin" else "Start with Windows", changed=self.at_login)
        self.column.addWidget(row(self.login.accessibleName(), self.login))
        self.column.addWidget(row("Who made what", self.button("Credits", lambda: CreditsDialog(app.library, self).exec())))
        self.note = QLabel(objectName="hint", font=theme.font(13), wordWrap=True)
        self.note.hide()
        self.column.addWidget(self.note)
        self.column.addStretch()
        self.refresh()

    @staticmethod
    def button(text: str, do, name: str = "") -> QPushButton:
        b = QPushButton(text, font=theme.font(14, QFont.Weight.DemiBold))
        b.clicked.connect(lambda: do())
        if name:
            b.setAccessibleName(name)
        return b

    def refresh(self) -> None:
        app, rules = self.app, self.app.quiet.rules
        self.quiet.setChecked(rules.on)
        self.full.setChecked(rules.full_screen)
        self.typing.setChecked(rules.typing)
        self.sub.setEnabled(rules.on)
        names = [system.app_name(a) for a in rules.apps]
        more = f" and {len(names) - 3} more" if len(names) > 3 else ""
        self.apps.word.setText(f"Stay hidden in {', '.join(names[:3])}{more}" if names else "Stay hidden in chosen apps")
        for kind, s in self.nudges.items():
            s.setChecked(kind in app.desk.nudges.on)
            self.every[kind].setCurrentIndex(EVERY.index(app.desk.nudges.every[kind]))
        self.keys.rest()
        self.look.setCurrentIndex(self.look.findData(app.library.style))
        self.size_by.setValue(app.size)
        self.jumps.setCurrentIndex(self.jumps.findData(app.jumps))
        self.multiply.setChecked(app.multiply)
        counts = sorted({*CHOICES, app.max_out})
        self.most.clear()
        self.most.addItems([str(n) for n in counts])
        self.most.setCurrentIndex(counts.index(app.max_out))
        login = system.at_login()
        self.login.setEnabled(login is not None)
        self.login.setChecked(bool(login))
        entries = app.library.entries
        self.stage.show_pet((entries.get(next(iter(app.out), "").partition("#")[0]) or entries["shiba"]).pet)
        self.stage.act("sleep" if rules.on else "happy", lean(app.size, 2.0))
        self.word.setText(QUIET if rules.on else LIVELY)

    def rule(self, name: str, on: bool) -> None:
        setattr(self.app.quiet.rules, name, on)
        self.app.rules_changed()

    def sized(self) -> None:
        if self.size_by.value() != self.app.size:
            self.app.set_size(self.size_by.value())
            self.later.start()
        self.stage.act(self.stage.move_name, lean(self.app.size, 2.0))

    def edit_apps(self) -> None:
        AppsDialog(self.app, self).exec()

    def at_login(self, on: bool) -> None:
        fine = system.set_at_login(on)
        self.note.setText("" if fine else "The system didn't allow that. You can add the app yourself in System Settings, under Login Items."
                          if sys.platform == "darwin" else "Windows didn't allow that. Look in Settings, under Apps, Startup.")
        self.note.setVisible(not fine)
        self.login.setChecked(bool(system.at_login()))


class KeysButton(QPushButton):
    """Shows the shortcut. Click it, then press another one."""
    listening = False

    def __init__(self, app: "App") -> None:
        super().__init__(font=theme.font(14), clicked=self.listen)
        self.app = app
        self.setToolTip("Click to choose another shortcut")

    def rest(self) -> None:
        self.listening = False
        self.setText(self.app.keys.text)
        self.setAccessibleName(f"Hide every pet: {self.app.keys.text}. Press to change")

    def listen(self) -> None:
        self.listening = True
        self.setText("Press the new keys")

    def focusOutEvent(self, e) -> None:
        self.rest()
        super().focusOutEvent(e)

    def event(self, e) -> bool:
        if self.listening and e.type() == e.Type.ShortcutOverride:      # so our own shortcuts don't act on it
            e.accept()
            return True
        return super().event(e)

    def keyPressEvent(self, e) -> None:
        if not self.listening:
            super().keyPressEvent(e)
            return
        if e.key() == Qt.Key.Key_Escape:
            self.rest()
        elif e.key() not in (Qt.Key.Key_Shift, Qt.Key.Key_Control, Qt.Key.Key_Alt, Qt.Key.Key_Meta, Qt.Key.Key_AltGr):
            self.take(e.key(), e.modifiers(), e.nativeVirtualKey())

    def take(self, key: int, modifiers: Qt.KeyboardModifier, code: int) -> None:
        held = [(bit, sign) for name, bit, sign in system.MODS if modifiers & getattr(Qt.KeyboardModifier, name)]
        letter = Qt.Key.Key_A <= key <= Qt.Key.Key_Z or Qt.Key.Key_0 <= key <= Qt.Key.Key_9
        if not letter or len(held) < 2:           # one modifier would take over things like Copy in every app
            self.setText("Two of " + ", ".join(sign for _, _, sign in system.MODS) + " and a letter")
            return
        keys = Keys(code, sum(bit for bit, _ in held), system.JOIN.join([*(sign for _, sign in held), chr(key)]))
        if self.app.set_keys(keys):
            self.rest()
        else:
            self.setText("Another app uses that. Try again")


class AppsDialog(QDialog):
    """The apps open now, and the ones already chosen. Saves at once."""

    def __init__(self, app: "App", parent: SettingsWindow) -> None:
        super().__init__(parent)
        self.app = app
        self.setWindowTitle("Stay hidden in these apps")
        self.setMinimumWidth(400)
        self.column = QVBoxLayout(self)
        self.column.setContentsMargins(24, 20, 24, 20)
        self.column.setSpacing(2)
        self.column.addWidget(QLabel("Pets leave while one of these is in front. Open an app first to see it here.",
                                     objectName="hint", font=theme.font(13), wordWrap=True))
        self.column.addSpacing(8)
        chosen = app.quiet.rules.apps
        listed = {a: system.app_name(a) for a in chosen} | {a: n for a, n in system.running_apps() if a not in chosen}
        self.switches, inside, scroll = {}, QWidget(objectName="form"), QScrollArea(widgetResizable=True)
        lines = QVBoxLayout(inside)
        lines.setContentsMargins(0, 0, 18, 0)
        lines.setSpacing(2)
        for a, name in listed.items():
            self.switches[a] = Switch(name, a in chosen, lambda _on: self.changed())
            lines.addWidget(row(name, self.switches[a]))
        lines.addStretch()
        scroll.setWidget(inside)
        scroll.setMinimumHeight(min(400, 38 * len(listed) + 4))
        self.column.addWidget(scroll, 1)
        self.column.addSpacing(12)
        done = QPushButton("Done", objectName="main", font=theme.font(14, QFont.Weight.DemiBold), clicked=self.accept, default=True)
        self.column.addWidget(done, alignment=Qt.AlignmentFlag.AlignLeft)
        self.setStyleSheet(theme.sheet())

    def changed(self) -> None:
        self.app.quiet.rules.apps = [a for a, s in self.switches.items() if s.isChecked()]
        self.app.rules_changed()
