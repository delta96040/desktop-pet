"""Pets other people made and shared. Apart from Twitch mode, this is the only window that uses the internet."""
from typing import TYPE_CHECKING

from PySide6.QtCore import QBuffer, QEvent, QIODevice, QSize, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QFont, QImage, QImageReader, QKeySequence, QShortcut
from PySide6.QtWidgets import (QButtonGroup, QComboBox, QHBoxLayout, QLabel, QPushButton, QRadioButton, QScrollArea,
                               QStackedWidget, QVBoxLayout, QWidget)

from petapp.features import community
from petapp.features.community import Shared
from petapp.importing.source import Problem
from petapp.pets.pack import unpack
from petapp.ui import theme
from petapp.ui.box import Box, ink_of, picture
from petapp.ui.fetch import MISSING, Fetch
from petapp.ui.notice import Notice
from petapp.ui.pets_window import Shelf

if TYPE_CHECKING:
    from petapp.app import App

WHO = (("mine", "I did", "Other people can add it, with your name on the box."),
       ("free", "It's free to share", "We'll ask for a link to where it says so, and show it on the box."),
       ("other", "It's someone else's", "You can still keep it on your own desktop. Only its owner can say yes to sharing."))


def small_picture(data: bytes | None) -> QImage:
    """A picture from the internet, read as WebP only and never larger than expected."""
    buffer = QBuffer()
    buffer.setData(data or b"")
    buffer.open(QIODevice.OpenModeFlag.ReadOnly)
    reader = QImageReader(buffer, b"webp")
    size = reader.size()
    if not size.isValid() or size.width() > 1500 or size.height() > 1500:
        return QImage()
    return reader.read().scaled(QSize(260, 260), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)


class SharedBox(QWidget):
    """A box with the artist's name and a Get button under it."""

    def __init__(self, pet: Shared, get) -> None:
        super().__init__()
        self.pet, self.name = pet, pet.name
        self.box = Box(pet.name, ink_of(pet.ink), pet.shape, None)
        self.box.art = picture(QImage())
        self.box.setFocusPolicy(Qt.FocusPolicy.NoFocus)          # the button does the work
        self.box.clicked.connect(lambda: self.button.click())
        self.button = QPushButton("Get", font=theme.font(13, QFont.Weight.DemiBold), clicked=lambda: get(self))
        self.button.setAccessibleName(f"Get {pet.name}")
        by = QLabel(objectName="hint", font=theme.font(13), textFormat=Qt.TextFormat.PlainText)
        by.setText(by.fontMetrics().elidedText(pet.by, Qt.TextElideMode.ElideRight, 88))
        by.setToolTip(pet.by)
        line, column = QHBoxLayout(), QVBoxLayout(self)
        line.setContentsMargins(4, 0, 4, 0)
        line.addWidget(by, 1)
        line.addWidget(self.button)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(2)
        column.addWidget(self.box)
        column.addLayout(line)
        self.setFixedSize(self.box.width(), self.box.height() + 36)

    def got(self) -> None:
        self.button.setText("Added")
        self.button.setEnabled(False)


class CommunityWindow(QWidget):
    def __init__(self, app: "App") -> None:
        super().__init__()
        self.app, self.fetch = app, Fetch()
        self.got: set[str] = set()
        self.open_now = False                     # does the community exist yet?
        self.setObjectName("page")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setWindowTitle("Community")
        self.setMinimumSize(720, 480)
        self.resize(1040, 640)
        self.shelf, scroll = Shelf(extra=36), QScrollArea(widgetResizable=True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(self.shelf)
        self.pages, self.scroll, self.notice = QStackedWidget(), scroll, QWidget()
        self.pages.addWidget(scroll)
        self.pages.addWidget(self.notice)
        self.word = QLabel(objectName="hint", font=theme.font(14), wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        self.word.setContentsMargins(34, 8, 30, 14)
        self.word.hide()
        left = QVBoxLayout()
        left.setSpacing(0)
        left.addWidget(self.pages, 1)
        left.addWidget(self.word)
        both = QHBoxLayout(self)
        both.setContentsMargins(0, 0, 0, 0)
        both.setSpacing(0)
        both.addLayout(left, 1)
        both.addWidget(self.make_side())
        QShortcut(QKeySequence(QKeySequence.StandardKey.Close), self, self.close)
        self.setStyleSheet(theme.sheet())
        self.choose()

    # what's there
    def load(self) -> None:
        self.fetch.stop()
        self.fill_mine()
        self.show_notice("Looking for shared pets", "", [], "idle")
        self.fetch.get(community.BASE + "pets.json", community.LIST_LIMIT, self.arrived)

    def arrived(self, data: bytes | None, why: str) -> None:
        try:
            pets = community.read(data) if data is not None else []
        except ValueError:
            data, why = None, "damaged"
        self.open_now = data is not None
        self.choose()
        if why == MISSING:
            self.show_notice("The community isn't open yet", "Pets that people share will show up here once it is. "
                             "Until then, these artists make pets you can add.", [("Find more pets", self.app.open_more)], "sleep")
        elif data is None:
            self.show_notice("Can't reach the community", "Check your internet connection. Your own pets work as usual.",
                             [("Try again", self.load)], "sleep")
        elif not pets:
            self.show_notice("No one has shared a pet yet", "Yours could be the first.", [("Find more pets", self.app.open_more)], "happy")
        else:
            boxes = [SharedBox(p, self.get) for p in pets]
            for b in boxes:
                if b.pet.id in self.got:
                    b.got()
                self.fetch.get(community.BASE + b.pet.picture, community.PICTURE_LIMIT, lambda d, _why, b=b: self.show_picture(b, d))
            self.shelf.fill(boxes)
            self.pages.setCurrentWidget(self.scroll)

    @staticmethod
    def show_picture(b: SharedBox, data: bytes | None) -> None:
        image = small_picture(data)
        if not image.isNull():
            b.box.art = picture(image)
            b.box.update()

    def show_notice(self, title: str, text: str, buttons: list, pose: str) -> None:
        self.pages.removeWidget(self.notice)
        self.notice.deleteLater()
        self.notice = QWidget()
        room = QVBoxLayout(self.notice)
        room.setContentsMargins(34, 40, 30, 24)
        room.addWidget(Notice(self.app.picture("tabby", pose), title, text, buttons))
        self.pages.addWidget(self.notice)
        self.pages.setCurrentWidget(self.notice)

    def say(self, text: str) -> None:
        self.word.setText(text)
        self.word.setVisible(bool(text))

    # getting one
    def get(self, b: SharedBox) -> None:
        b.button.setEnabled(False)
        b.button.setText("Getting")
        self.say("")
        self.fetch.get(community.BASE + b.pet.file, community.PET_LIMIT, lambda data, _why: self.check(b, data))

    def check(self, b: SharedBox, data: bytes | None) -> None:
        if data is None:
            self.failed(b, f"{b.pet.name} couldn't be downloaded. Check your internet connection, then try again.")
            return
        place = self.app.library.bench()
        file = place / f"{b.pet.id}.petpack"
        try:
            file.write_bytes(data)
            pet = unpack(file, place / "pet")
        except (Problem, OSError):
            self.failed(b, f"{b.pet.name} arrived damaged, so it wasn't added. Try again later.")
            return
        self.app.library.keep(pet.sheet.parent, b.pet.name, pet.ink, "free", pet.artist or b.pet.by)
        self.got.add(b.pet.id)
        b.got()
        self.app.pets_changed()
        self.say(f"{b.pet.name} is on your shelf.")

    def failed(self, b: SharedBox, why: str) -> None:
        b.button.setEnabled(True)
        b.button.setText("Get")
        self.say(why)

    # sharing one of yours
    def make_side(self) -> QWidget:
        side = QWidget(objectName="side")
        side.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        side.setFixedWidth(300)
        self.mine = QComboBox(font=theme.font(14))
        self.mine.setAccessibleName("Pet to share")
        self.mine.currentIndexChanged.connect(self.picked)
        self.none = QLabel("Add a pet of your own first, then you can share it here.", objectName="sideword", font=theme.font(14), wordWrap=True)
        self.who, column = QButtonGroup(self), QVBoxLayout(side)
        column.setContentsMargins(26, 26, 26, 24)
        column.setSpacing(6)
        column.addWidget(QLabel("Share your pet", font=theme.font(17, QFont.Weight.DemiBold)))
        column.addSpacing(8)
        column.addWidget(self.none)
        column.addWidget(self.mine)
        self.ask = QWidget()
        inside = QVBoxLayout(self.ask)
        inside.setContentsMargins(0, 12, 0, 0)
        inside.setSpacing(4)
        inside.addWidget(QLabel("Who made this character?", font=theme.font(14, QFont.Weight.DemiBold)))
        for i, (_key, text, _why) in enumerate(WHO):
            r = QRadioButton(text, font=theme.font(14))
            self.who.addButton(r, i)
            inside.addWidget(r)
        self.who.idClicked.connect(lambda _: self.choose())
        self.why = QLabel(objectName="hint", font=theme.font(13), wordWrap=True)
        self.share = QPushButton("Share it", objectName="main", font=theme.font(14, QFont.Weight.DemiBold), clicked=self.share_it)
        inside.addSpacing(6)
        inside.addWidget(self.why)
        inside.addSpacing(8)
        inside.addWidget(self.share, alignment=Qt.AlignmentFlag.AlignLeft)
        column.addWidget(self.ask)
        column.addStretch()
        return side

    def fill_mine(self) -> None:
        yours = [e for e in self.app.library.entries.values() if e.own and e.pet]
        self.mine.blockSignals(True)
        self.mine.clear()
        for e in yours:
            self.mine.addItem(e.name, e.id)
        self.mine.blockSignals(False)
        for w in (self.mine, self.ask):
            w.setVisible(bool(yours))
        self.none.setVisible(not yours)
        self.picked()

    def picked(self) -> None:
        e = self.app.library.entries.get(self.mine.currentData())
        owner = e.pet.owner if e and e.pet else "mine"
        self.who.button([k for k, _, _ in WHO].index(owner)).setChecked(True)
        self.choose()

    def choose(self) -> None:
        key, _, why = WHO[max(0, self.who.checkedId())]
        if key != "other" and not self.open_now:
            why = "Sharing starts when the community opens. You can already save it as a file and give it to a friend."
        self.why.setText(why)
        self.share.setText("Share it" if self.open_now or key == "other" else "Save as a file")
        self.share.setEnabled(key != "other")

    def share_it(self) -> None:
        """Saves the file, then opens our page, where the user adds it themselves. Nothing is sent from here."""
        self.app.open_pets()
        if self.app.pets_window.share(self.mine.currentData()) and self.open_now:
            QDesktopServices.openUrl(QUrl(community.SHARE))

    def closeEvent(self, e) -> None:
        self.fetch.stop()
        super().closeEvent(e)

    def changeEvent(self, e) -> None:
        if e.type() == QEvent.Type.ThemeChange:
            self.setStyleSheet(theme.sheet())
        super().changeEvent(e)
