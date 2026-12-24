"""Listens for the `pet` command. Only this person's own programs can reach it, and only on this computer."""
import json
from collections.abc import Callable

from PySide6.QtCore import QObject
from PySide6.QtNetwork import QLocalServer, QLocalSocket

from petapp import paths

BIGGEST = 4096


class Link(QObject):
    def __init__(self, heard: Callable[[dict], None]) -> None:
        super().__init__()
        self.heard, self.server = heard, QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self.server.newConnection.connect(self.welcome)

    def listen(self) -> bool:
        if self.server.listen(paths.channel()):
            return True
        QLocalServer.removeServer(paths.channel())    # left over from a crash
        return self.server.listen(paths.channel())

    def close(self) -> None:
        self.server.close()

    def welcome(self) -> None:
        while (guest := self.server.nextPendingConnection()) is not None:
            guest.readyRead.connect(lambda guest=guest: self.read(guest))
            guest.disconnected.connect(guest.deleteLater)
            self.read(guest)

    def read(self, guest: QLocalSocket) -> None:
        if not guest.canReadLine():
            if guest.bytesAvailable() > BIGGEST:
                guest.abort()
            return
        try:
            message = json.loads(bytes(guest.readLine(BIGGEST).data()))
        except ValueError:
            message = None
        if isinstance(message, dict):
            guest.write(b"ok\n")
            guest.flush()
            self.heard(message)
        guest.disconnectFromServer()
