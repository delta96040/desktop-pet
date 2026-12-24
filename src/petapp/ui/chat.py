"""The connection to Twitch chat. It joins as a guest, which can only read."""
import random
from collections.abc import Callable

from PySide6.QtCore import QObject, QTimer
from PySide6.QtNetwork import QAbstractSocket, QSslSocket

from petapp.features.stream import Line, read

OFF, TRYING, ON, LOST, NOBODY = "off", "trying", "on", "lost", "nobody"
WAITS = (2, 5, 15, 30, 60)          # seconds before each new try
JOINING, SILENT = 12_000, 400_000   # Twitch sends something at least every five minutes
LONGEST = 1 << 16


class Chat(QObject):
    host, port, secure = "irc.chat.twitch.tv", 6697, True

    def __init__(self, heard: Callable[[Line], None], changed: Callable[[], None]) -> None:
        super().__init__()
        self.heard, self.changed = heard, changed
        self.state, self.channel, self.tries = OFF, "", 0
        self.socket: QSslSocket | None = None
        self.again = QTimer(self, singleShot=True, timeout=self.open)
        self.join = QTimer(self, singleShot=True, interval=JOINING, timeout=self.no_answer)
        self.alive = QTimer(self, singleShot=True, interval=SILENT, timeout=self.lost)

    def start(self, channel: str) -> None:
        self.stop()
        self.channel, self.tries = channel, 0
        self.open()

    def stop(self) -> None:
        self.drop()
        self.again.stop()
        self.become(OFF)

    def become(self, state: str) -> None:
        if state != self.state:
            self.state = state
            self.changed()

    def open(self) -> None:
        self.drop()
        if self.state != LOST:
            self.become(TRYING)
        s = self.socket = QSslSocket(self)
        s.readyRead.connect(lambda: self.arrived(s))
        s.errorOccurred.connect(lambda _: s is self.socket and self.lost())
        s.disconnected.connect(lambda: s is self.socket and self.lost())
        self.join.start()
        if self.secure:
            s.encrypted.connect(lambda: self.hello(s))
            s.connectToHostEncrypted(self.host, self.port)
        else:
            s.connected.connect(lambda: self.hello(s))
            s.connectToHost(self.host, self.port)

    def drop(self) -> None:
        s, self.socket = self.socket, None
        self.join.stop()
        self.alive.stop()
        if s:
            s.abort()
            s.deleteLater()

    def hello(self, s: QSslSocket) -> None:
        self.say("CAP REQ :twitch.tv/tags twitch.tv/commands", f"NICK justinfan{random.randint(10000, 99999)}", f"JOIN #{self.channel}")

    def say(self, *lines: str) -> None:
        if self.socket and self.socket.state() == QAbstractSocket.SocketState.ConnectedState:
            self.socket.write("".join(f"{x}\r\n" for x in lines).encode())

    def arrived(self, s: QSslSocket) -> None:
        self.alive.start()
        while s is self.socket and s.canReadLine():
            line = read(bytes(s.readLine(LONGEST).data()).decode("utf-8", "replace"))
            if line.command == "PING":
                self.say(f"PONG :{line.text}")
            elif line.command == "ROOMSTATE":                 # the channel exists and we're in
                self.join.stop()
                self.tries = 0
                self.become(ON)
            elif line.command == "RECONNECT":
                self.lost()
            elif line.command == "PRIVMSG" and self.state == ON:
                self.heard(line)
        if s is self.socket and s.bytesAvailable() > LONGEST:
            self.lost()

    def no_answer(self) -> None:
        """Twitch says nothing at all about a channel that doesn't exist."""
        joined = self.socket and self.socket.state() == QAbstractSocket.SocketState.ConnectedState
        if joined and self.state == TRYING:
            self.drop()
            self.become(NOBODY)
        else:
            self.lost()

    def lost(self) -> None:
        self.drop()
        self.become(LOST)
        self.again.start(WAITS[min(self.tries, len(WAITS) - 1)] * 1000)
        self.tries += 1
