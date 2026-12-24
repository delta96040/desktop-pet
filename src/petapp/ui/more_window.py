"""Links to artists who make desktop pets. The pages open in the user's own browser; nothing is loaded here."""
from PySide6.QtCore import QEvent, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from petapp.features.community import ARTISTS
from petapp.ui import theme
from petapp.ui.controls import row


class MoreWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("page")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setWindowTitle("Find more pets")
        self.setMinimumSize(520, 400)
        self.resize(680, 660)
        inside = QWidget(objectName="form")
        lines = QVBoxLayout(inside)
        lines.setContentsMargins(34, 20, 34, 12)
        lines.setSpacing(6)
        lines.addWidget(QLabel("Download a pet from the artist's page, then drop the file on your Pets window.",
                               objectName="hint", font=theme.font(14), wordWrap=True))
        lines.addSpacing(4)
        self.buttons = []
        for name, what, price, url in ARTISTS:
            b = QPushButton("Open page", font=theme.font(14, QFont.Weight.DemiBold))
            b.setAccessibleName(f"Open {name}'s page in your browser")
            b.setToolTip(url)
            b.clicked.connect(lambda _=False, url=url: QDesktopServices.openUrl(QUrl(url)))
            line = row(name, b)
            line.word.setTextFormat(Qt.TextFormat.RichText)
            line.word.setText(f"<b>{name}</b><br>{what}. {price}.")
            lines.addWidget(line)
            self.buttons.append(b)
        lines.addStretch()
        scroll = QScrollArea(widgetResizable=True)
        scroll.setWidget(inside)
        foot = QLabel("These artists aren't part of this app. Pets you add this way stay on your computer. "
                      "Artists can ask to be added or removed on our GitHub page.", objectName="hint", font=theme.font(13), wordWrap=True)
        foot.setContentsMargins(34, 12, 34, 20)
        page = QVBoxLayout(self)
        page.setContentsMargins(0, 0, 0, 0)
        page.setSpacing(0)
        page.addWidget(scroll, 1)
        page.addWidget(foot)
        for keys in (QKeySequence(QKeySequence.StandardKey.Close), QKeySequence("Esc")):
            QShortcut(keys, self, self.close)
        self.setStyleSheet(theme.sheet())

    def changeEvent(self, e) -> None:
        if e.type() == QEvent.Type.ThemeChange:
            self.setStyleSheet(theme.sheet())
        super().changeEvent(e)
