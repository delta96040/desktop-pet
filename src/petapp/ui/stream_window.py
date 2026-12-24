"""The Twitch window: your channel, one button, and what viewers' pets may do."""
from typing import TYPE_CHECKING

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton

from petapp.features.stream import MOSTS, QUIETS
from petapp.ui import theme
from petapp.ui.chat import LOST, NOBODY, OFF, ON, TRYING
from petapp.ui.controls import Switch, TwoSides, row

if TYPE_CHECKING:
    from petapp.app import App

ABOUT = "Everyone who chats gets a pet with their name on it."


class StreamWindow(TwoSides):
    def __init__(self, app: "App") -> None:
        super().__init__("Twitch", 860, 560)
        self.app, self.wrong = app, False
        self.column.addWidget(QLabel("Your Twitch channel", font=theme.font(14, QFont.Weight.DemiBold)))
        self.column.addSpacing(8)
        self.channel = QLineEdit(app.stream.channel, font=theme.font(14), placeholderText="Channel name", maxLength=80)
        self.channel.setAccessibleName("Your Twitch channel")
        self.channel.returnPressed.connect(self.press)
        self.channel.textEdited.connect(lambda _: self.typed())
        self.go = QPushButton(objectName="main", font=theme.font(14, QFont.Weight.DemiBold), clicked=self.press)
        line = QHBoxLayout()
        line.setSpacing(12)
        line.addWidget(self.channel, 1)
        line.addWidget(self.go)
        self.column.addLayout(line)
        self.column.addSpacing(8)
        self.say = QLabel(objectName="hint", font=theme.font(13), wordWrap=True)
        self.column.addWidget(self.say)

        self.heading("Viewers' pets")
        self.most = self.choice("At most", [(str(n), n) for n in MOSTS], lambda n: app.stream.choose(most=n))
        self.quiet = self.choice("Goes home after being quiet for", [(f"{n} min", n) for n in QUIETS], lambda n: app.stream.choose(quiet=n))
        self.names = Switch("Show names", app.stream.names, lambda on: app.stream.choose(names=on))
        self.column.addWidget(row("Show names", self.names))

        self.heading("What viewers can type", "!walk  !climb  !dance  !sit  !sleep\n!pet frog picks a pet. Any other message makes it jump.")
        self.heading("On your stream", "Pets show when you share your whole screen, not a single window. They hide in full-screen apps and games "
                     "unless you turn that off in Settings. Pets you added for home use only are never given to viewers.")
        self.column.addStretch()
        self.refresh()

    def choice(self, name: str, options: list[tuple[str, int]], do) -> QComboBox:
        box = QComboBox(font=theme.font(14))
        box.setAccessibleName(name)
        for text, n in options:
            box.addItem(text, n)
        box.activated.connect(lambda _: do(box.currentData()))
        self.column.addWidget(row(name, box))
        return box

    def typed(self) -> None:
        self.wrong = False
        self.refresh()

    def press(self) -> None:
        stream = self.app.stream
        if stream.running and stream.chat.state != NOBODY:
            stream.stop()
        else:
            self.wrong = not stream.start(self.channel.text())
            if not self.wrong:
                self.channel.setText(stream.channel)
        self.refresh()

    def refresh(self) -> None:
        s = self.app.stream
        state, here = s.chat.state, len(s.pets)
        busy = state in (TRYING, ON, LOST)
        self.say.setText("That isn't a channel name. It's the last part of twitch.tv/name." if self.wrong else {
            OFF: "It only reads your chat, so there's no Twitch login. Names aren't saved, and messages are never shown.",
            TRYING: "Connecting to Twitch.",
            ON: f"Connected to {s.channel}. " + ("Waiting for someone to chat." if not here else f"{here} viewer{'s' * (here != 1)} with a pet out."),
            LOST: "Can't reach Twitch. Check your internet connection. Trying again by itself.",
            NOBODY: f"Twitch has no channel called {s.channel}. Check the spelling."}[state])
        self.go.setText("Disconnect" if busy else "Connect")
        self.channel.setEnabled(not busy)
        self.most.setCurrentIndex(self.most.findData(s.guests.most))
        self.quiet.setCurrentIndex(self.quiet.findData(s.guests.quiet))
        self.names.setChecked(s.names)
        self.stage.show_pet(self.app.library.entries["shiba"].pet)
        move = "happy" if state == ON else "idle"
        if self.stage.move_name != move:
            self.stage.act(move)
        self.word.setText(ABOUT)
