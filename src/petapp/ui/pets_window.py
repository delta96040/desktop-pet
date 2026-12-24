"""The Pets window: every pet in its box, on a shelf."""
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import QEvent, QFile, QPoint, Qt
from PySide6.QtGui import QContextMenuEvent, QImage, QKeySequence, QShortcut
from PySide6.QtWidgets import (QButtonGroup, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton,
                               QScrollArea, QStackedWidget, QVBoxLayout, QWidget)

from petapp.importing.source import Problem
from petapp.pets import labels
from petapp.pets.library import Entry
from petapp.pets.pack import write_pack
from petapp.platform.base import Item
from petapp.ui import theme
from petapp.ui.box import BLANK, HIGH, RISE, WIDE, Box, ink_of, still
from petapp.ui.menus import show_menu
from petapp.ui.notice import Notice

if TYPE_CHECKING:
    from petapp.app import App

SIDE, GAP, DOWN = 30, 14, 6
KEYS = {Qt.Key.Key_Left: (-1, 0), Qt.Key.Key_Right: (1, 0), Qt.Key.Key_Up: (0, -1), Qt.Key.Key_Down: (0, 1)}


class Shelf(QWidget):
    """Places boxes in rows that fill the width."""

    def __init__(self, extra: int = 0) -> None:
        super().__init__()
        self.extra = extra                         # room under each box
        self.setObjectName("shelf")
        self.boxes: list[Box] = []
        self.across = 1

    def fill(self, boxes: list[Box]) -> None:
        for b in self.boxes:
            if b not in boxes:
                b.hide()
        self.boxes = boxes
        for before, b in zip([None, *boxes], boxes):
            b.setParent(self)
            b.show()
            if before:
                QWidget.setTabOrder(before, b)
        self.arrange()

    def arrange(self) -> None:
        w, h, room = WIDE + 8, HIGH + RISE + 14 + self.extra, self.width() - 2 * SIDE
        self.across = max(1, (room + GAP) // (w + GAP))
        step = w + (min(40, (room - w * self.across) // (self.across - 1)) if self.across > 1 else 0)
        for i, b in enumerate(self.boxes):
            b.move(SIDE + i % self.across * step, i // self.across * (h + DOWN))
        rows = -(-len(self.boxes) // self.across)
        self.setMinimumHeight(rows * (h + DOWN) + 22)

    def resizeEvent(self, _event) -> None:
        self.arrange()

    def keyPressEvent(self, e) -> None:
        now = self.focusWidget()
        if e.key() in KEYS and now in self.boxes:
            dx, dy = KEYS[e.key()]
            to = self.boxes.index(now) + dx + dy * self.across
            if 0 <= to < len(self.boxes):
                self.boxes[to].setFocus(Qt.FocusReason.TabFocusReason)
            return
        super().keyPressEvent(e)


class PetsWindow(QWidget):
    def __init__(self, app: "App", add: Callable[[Path | None], None]) -> None:
        super().__init__()
        self.app, self.add, self.kind = app, add, "All"
        self.setObjectName("page")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setWindowTitle("Pets")
        self.setMinimumSize(720, 480)
        self.resize(1080, 644)
        self.setAcceptDrops(True)
        self.boxes: dict[str, Box] = {}
        self.blank = Box("Drop a picture, GIF or Shimeji folder here", BLANK, "circle", None)
        self.blank.setAccessibleName("Add a pet")
        self.blank.clicked.connect(lambda: self.add(None))

        self.top, self.filters = QHBoxLayout(), QButtonGroup(self)
        self.top.setContentsMargins(SIDE - 5, 14, SIDE, 10)
        self.top.setSpacing(4)
        self.find = QLineEdit(placeholderText="Find a pet", clearButtonEnabled=True, font=theme.font(14))
        self.find.setAccessibleName("Find a pet")
        self.find.setFixedWidth(200)
        self.find.textChanged.connect(lambda _: self.show_boxes())
        self.top.addStretch()
        self.top.addWidget(self.find)
        self.filters.buttonClicked.connect(self.pick)

        self.shelf, self.scroll = Shelf(), QScrollArea(widgetResizable=True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setWidget(self.shelf)
        self.pages, self.notice = QStackedWidget(), None
        self.pages.addWidget(self.scroll)
        self.word = QLabel(objectName="hint", font=theme.font(14), wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        self.word.setContentsMargins(SIDE + 4, 10, SIDE, 14)
        self.word.hide()

        page = QVBoxLayout(self)
        page.setContentsMargins(0, 0, 0, 0)
        page.setSpacing(0)
        page.addLayout(self.top)
        page.addWidget(self.pages, 1)
        page.addWidget(self.word)
        foot = QHBoxLayout()
        foot.setContentsMargins(SIDE - 5, 4, SIDE, 12)
        foot.setSpacing(4)
        for text, go in (("Community", app.open_community), ("Find more pets", app.open_more), ("Settings", app.open_settings)):
            foot.addWidget(QPushButton(text, objectName="filter", font=theme.font(14), clicked=lambda _=False, go=go: go()))
        foot.insertStretch(2)
        page.addLayout(foot)
        QShortcut(QKeySequence(QKeySequence.StandardKey.Close), self, self.close)
        QShortcut(QKeySequence(QKeySequence.StandardKey.Find), self, self.find.setFocus)
        self.setStyleSheet(theme.sheet())
        self.reload()

    # filling the shelf
    def reload(self) -> None:
        """The pets themselves changed."""
        for b in self.boxes.values():
            b.setParent(None)
            b.deleteLater()
        self.boxes = {}
        for e in self.app.library.entries.values():
            pet = e.pet
            number = pet.number if pet and not e.own else 0
            note = "Repair" if not pet else "Home use" if e.own and pet.owner == "other" else ""
            b = Box(e.name, ink_of(pet.ink) if pet else BLANK, pet.shape if pet else "circle", e.folder / "big.webp",
                    f"No. {number}" if number else "Yours" if e.own else "", note)
            b.clicked.connect(lambda _=False, i=e.id: self.press(i))
            b.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            b.customContextMenuRequested.connect(lambda at, i=e.id, b=b: self.menu(i, b.mapToGlobal(at)))
            b.is_out = bool(self.app.same(e.id))
            b.open_by = float(b.is_out)
            b.describe()
            self.boxes[e.id] = b
        kinds = [k for k in labels.KINDS if any(e.kind == k for e in self.app.library.entries.values())]
        for b in self.filters.buttons():
            self.filters.removeButton(b)
            self.top.removeWidget(b)
            b.deleteLater()
        for i, k in enumerate(["All", "Out now", *kinds]):
            b = QPushButton(k, objectName="filter", checkable=True, font=theme.font(14))
            self.filters.addButton(b)
            self.top.insertWidget(i, b)
            b.setChecked(k == self.kind)
        self.show_boxes()

    def show_out(self) -> None:
        """A pet came out or went home."""
        for pet_id, b in self.boxes.items():
            b.set_out(bool(self.app.same(pet_id)))
        if self.kind == "Out now":
            self.show_boxes()

    def pick(self, button: QPushButton) -> None:
        self.kind = button.text()
        self.show_boxes()

    def matches(self, e: Entry) -> bool:
        if self.kind == "Out now" and not self.app.same(e.id) or self.kind in labels.KINDS and e.kind != self.kind:
            return False
        return self.find.text().strip().casefold() in e.name.casefold()

    def show_boxes(self) -> None:
        entries, text = self.app.library.entries, self.find.text().strip()
        found = [self.boxes[e.id] for e in entries.values() if e.id in self.boxes and self.matches(e)]
        self.say("")
        if self.kind == "Out now" and not self.app.out and not text:
            self.shelf.fill([])
            self.show_notice(self.app.picture("tabby", "sleep"), "Every pet is in its box",
                             "Bring one out and it will drop onto your desktop.", [("Bring a pet out", self.show_all)])
            return
        if self.kind == "All" and not text:
            found.append(self.blank)
        self.shelf.fill(found)
        self.pages.setCurrentWidget(self.scroll)
        if not found:
            self.say(f'No pet called "{text}" here. Try All, or look in Community.')

    def show_all(self) -> None:
        self.kind = "All"
        self.filters.buttons()[0].setChecked(True)
        self.find.clear()
        self.show_boxes()

    def show_new(self, pet_id: str) -> None:
        """A pet has just been put on the shelf."""
        self.show_all()
        box = self.boxes[pet_id]
        self.shelf.arrange()
        self.scroll.ensureWidgetVisible(box)
        box.setFocus()
        self.say(f"{self.app.library.entries[pet_id].name} is on the shelf. Click its box to bring it out.")

    def say(self, text: str) -> None:
        self.word.setText(text)
        self.word.setVisible(bool(text))

    def show_notice(self, image: QImage, title: str, text: str, buttons: list, ghost: bool = False) -> None:
        if self.notice:
            self.pages.removeWidget(self.notice)
            self.notice.deleteLater()
        self.notice = QWidget()
        room = QVBoxLayout(self.notice)
        room.setContentsMargins(SIDE + 4, 26, SIDE, 24)
        room.addWidget(Notice(image, title, text, buttons, ghost))
        self.pages.addWidget(self.notice)
        self.pages.setCurrentWidget(self.notice)

    # using a box
    def press(self, pet_id: str) -> None:
        entry = self.app.library.entries[pet_id]
        self.say("")
        if entry.pet is None:
            can = self.app.library.can_repair(pet_id)
            self.show_notice(still(entry.folder / "big.webp"), entry.problem.rstrip("."),
                             "It stays in its box until it's repaired. Your other pets are fine." if can else
                             "There is no spare copy to repair it from. Add it again from the original file.",
                             ([("Repair", lambda: self.repair(pet_id))] if can else [("Choose a file", lambda: self.add(None))])
                             + [("Not now", self.show_all)], ghost=True)
        elif not self.app.same(pet_id) and self.app.swapping not in self.app.out and self.app.full:
            n = self.app.max_out
            self.say(f"{'Three pets are' if n == 3 else 'One pet is' if n == 1 else f'{n} pets are'} out, "
                     "which is the most at one time. Send one home first.")
        else:
            self.app.toggle(pet_id)
            if pet_id in self.app.out and self.app.verdict.hidden == "full screen":
                self.say(f"{entry.name} is out, but hides while an app fills the screen. You can change that in Settings.")

    def repair(self, pet_id: str) -> None:
        name = self.app.library.entries[pet_id].name
        try:
            self.app.library.repair(pet_id)
        except (Problem, OSError):
            self.show_all()
            self.say(f"{name} couldn't be repaired. Add it again from the original file.")
            return
        self.app.pets_changed()
        self.show_all()
        self.say(f"{name} is repaired.")

    def menu(self, pet_id: str, at: QPoint) -> None:
        e, items = self.app.library.entries[pet_id], []
        if e.pet:
            items = [Item("Send home" if self.app.same(pet_id) else "Bring out", lambda: self.press(pet_id))]
            if here := self.app.same(pet_id):
                items.append(Item("Duplicate", lambda: self.app.duplicate(here[0])))
            if e.pet.owner != "other":
                items.append(Item("Save as a file to share", lambda: self.share(pet_id)))
            items.append(Item(f"{e.name}'s settings", lambda: self.app.open_nature(pet_id)))
        if e.own:
            items += [Item(), Item("Move to the Trash", lambda: self.remove(pet_id))]
        if items:
            show_menu(self, items, at)

    def contextMenuEvent(self, e: QContextMenuEvent) -> None:
        """The menu key, on whichever box is selected."""
        chosen = next((i for i, b in self.boxes.items() if b.hasFocus()), "")
        if e.reason() == QContextMenuEvent.Reason.Keyboard and chosen:
            self.menu(chosen, self.boxes[chosen].mapToGlobal(QPoint(WIDE // 2, HIGH // 2)))

    def share(self, pet_id: str) -> bool:
        pet = self.app.library.entries[pet_id].pet
        safe = "".join(c for c in pet.name if c.isalnum() or c in " -_").strip() or "Pet"
        file, _ = QFileDialog.getSaveFileName(self, "Save as a file to share", str(Path.home() / f"{safe}.petpack"), "Pets (*.petpack)")
        if not file:
            return False
        to = Path(file) if file.endswith(".petpack") else Path(file + ".petpack")
        try:
            write_pack(pet, to)
        except OSError:
            self.say(f"{pet.name} couldn't be saved there. Choose another folder.")
            return False
        self.say(f"Saved as {to.name}. Anyone with this app can open it.")
        return True

    def remove(self, pet_id: str) -> None:
        name = self.app.library.entries[pet_id].name
        ask = QMessageBox(QMessageBox.Icon.NoIcon, "Pets", f"Move {name} to the Trash?", parent=self, textFormat=Qt.TextFormat.PlainText)
        ask.setInformativeText("It leaves your desktop and this shelf. You can still get its files back from the Trash.")
        yes = ask.addButton("Move to the Trash", QMessageBox.ButtonRole.AcceptRole)
        ask.addButton("Keep it", QMessageBox.ButtonRole.RejectRole)
        ask.exec()
        if ask.clickedButton() is yes:
            self.throw_away(pet_id)

    def throw_away(self, pet_id: str) -> None:
        name = self.app.library.entries[pet_id].name
        for i in self.app.same(pet_id):
            self.app.send_home(i)
        self.app.stream.pet_gone(pet_id)
        if self.app.library.remove(pet_id, lambda p: QFile.moveToTrash(str(p))):
            self.app.forget(pet_id)
            self.say(f"{name} is in the Trash.")
        else:
            self.say(f"{name} couldn't be moved to the Trash, so it's still here.")

    # dropping files
    def dragEnterEvent(self, e) -> None:
        if e.mimeData().hasUrls() and e.mimeData().urls()[0].isLocalFile():
            e.acceptProposedAction()

    def dropEvent(self, e) -> None:
        e.acceptProposedAction()
        self.add(Path(e.mimeData().urls()[0].toLocalFile()))

    def closeEvent(self, e) -> None:
        self.app.swapping = ""
        super().closeEvent(e)

    def changeEvent(self, e) -> None:
        if e.type() == QEvent.Type.ThemeChange:
            self.setStyleSheet(theme.sheet())
        super().changeEvent(e)
