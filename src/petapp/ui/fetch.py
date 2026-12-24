"""Gets small files from the internet, one address at a time, with a limit on size and time."""
from collections.abc import Callable

from PySide6.QtCore import QObject, QUrl
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

OFFLINE, MISSING = "offline", "missing"


class Fetch(QObject):
    def __init__(self) -> None:
        super().__init__()
        self.net = QNetworkAccessManager(self)
        self.busy: set[QNetworkReply] = set()

    def get(self, url: str, limit: int, done: Callable[[bytes | None, str], None]) -> None:
        """done(data, "") or done(None, why)."""
        ask = QNetworkRequest(QUrl(url))
        ask.setHeader(QNetworkRequest.KnownHeaders.UserAgentHeader, "desktop-pet")
        ask.setAttribute(QNetworkRequest.Attribute.RedirectPolicyAttribute, QNetworkRequest.RedirectPolicy.SameOriginRedirectPolicy)
        ask.setTransferTimeout(20_000)
        reply = self.net.get(ask)
        self.busy.add(reply)

        def grew(so_far: int, total: int) -> None:
            if max(so_far, total) > limit:
                reply.abort()

        def finished() -> None:
            self.busy.discard(reply)
            fine = reply.error() == QNetworkReply.NetworkError.NoError
            missing = reply.error() == QNetworkReply.NetworkError.ContentNotFoundError
            data = bytes(reply.readAll()) if fine else None
            reply.deleteLater()
            done(data, "" if fine else MISSING if missing else OFFLINE)
        reply.downloadProgress.connect(grew)
        reply.finished.connect(finished)

    def stop(self) -> None:
        for reply in list(self.busy):
            reply.abort()
