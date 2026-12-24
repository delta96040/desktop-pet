"""Add a pet: drop a file, see it move, fix anything unclear, say who made it."""
import shutil
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QEvent, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QIcon, QKeySequence, QPainter, QPen, QPixmap, QShortcut
from PySide6.QtWidgets import (QAbstractButton, QButtonGroup, QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout,
                               QLabel, QLineEdit, QPushButton, QRadioButton, QScrollArea, QSizePolicy, QSpinBox, QStackedWidget,
                               QToolButton, QVBoxLayout, QWidget)

from petapp.engine.clips import Player
from petapp.importing import draft as drafts
from petapp.importing.build import build
from petapp.importing.draft import MOVES, Draft
from petapp.importing.source import Problem
from petapp.pets import labels
from petapp.pets.library import Library
from petapp.pets.loader import PetFiles, load_pet
from petapp.pets.pack import is_pack, unpack
from petapp.ui import theme
from petapp.ui.box import HIGH, WIDE, draw_sleeve, ink_of, stamp, still
from petapp.ui.notice import Notice
from petapp.ui.work import Work

OWNERS = {"mine": "I did", "free": "It's free to share", "other": "It's someone else's, for my desktop only"}
ZOOM = 1.55


class Preview(QWidget):
    """The new box, with the pet moving on its label."""

    def __init__(self) -> None:
        super().__init__()
        self.setFixedSize(round(WIDE * ZOOM) + 24, round(HIGH * ZOOM) + 40)
        self.name, self.ink, self.shape, self.home = "", "teal", "circle", False
        self.pet: PetFiles | None = None
        self.sheet, self.player = QPixmap(), None
        self.clock = QTimer(self, singleShot=True, timeout=self.beat)

    def show_pet(self, pet: PetFiles, move: str = "idle") -> None:
        self.pet, self.sheet, self.player = pet, QPixmap(str(pet.sheet)), Player(pet.clips)
        self.play(move)

    def play(self, move: str) -> None:
        if self.player:
            self.player.play(move)
            self.clock.start(round(self.player.due * 1000))
            self.update()

    def beat(self) -> None:
        self.player.advance(self.player.due)
        self.update()
        if self.isVisible():
            self.clock.start(max(20, round(self.player.due * 1000)))

    def showEvent(self, _event) -> None:
        if self.player:
            self.clock.start(round(self.player.due * 1000))

    def art(self, p: QPainter, room: QRectF) -> None:
        if not self.pet:
            return
        (w, h), c, n, idle = self.pet.cell, self.player.clip, self.player.picture, self.pet.clips["idle"]
        k = min(room.height() / (idle.ground - idle.top), room.width() * 1.05 / (w * 0.9))
        at = QRectF(room.center().x() - w * k / 2, room.bottom() - c.ground * k, w * k, h * k)
        p.save()
        p.setClipRect(QRectF(12.5, 12.5, WIDE - 25, HIGH - 38))
        p.drawPixmap(at, self.sheet, QRectF(n % self.pet.columns * w, n // self.pet.columns * h, w, h))
        p.restore()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(12, 8)
        p.scale(ZOOM, ZOOM)
        draw_sleeve(p, self.name or " ", ink_of(self.ink), self.shape, self.art, "Yours")
        if self.home:
            stamp(p, "Home use", 40, HIGH - 14)


class Ink(QAbstractButton):
    def __init__(self, ink: str) -> None:
        super().__init__(checkable=True)
        self.ink = ink
        self.setFixedSize(42, 42)
        self.setAccessibleName(f"{labels.CHOICES[ink]} label")
        self.setToolTip(labels.CHOICES[ink])

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        paper, _, back = ink_of(self.ink)
        box = QRectF(5, 5, 32, 32)
        p.fillRect(box, QColor(paper))
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(back))
        p.drawEllipse(box.adjusted(8, 8, -8, -8))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(theme.INK), 2))
        p.drawRect(box)
        if self.isChecked() or self.hasFocus():
            p.setPen(QPen(QColor(theme.RED if self.isChecked() else theme.colours()["link"]), 2))
            p.drawRoundedRect(QRectF(1, 1, 40, 40), 3, 3)


def heading(text: str) -> QLabel:
    return QLabel(text, font=theme.font(14, QFont.Weight.DemiBold))


def hint(text: str = "") -> QLabel:
    return QLabel(text, objectName="hint", font=theme.font(13), wordWrap=True, textFormat=Qt.TextFormat.PlainText)


class AddWindow(QWidget):
    def __init__(self, library: Library, added: Callable[[str], None]) -> None:
        super().__init__()
        self.library, self.added = library, added
        self.setObjectName("page")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setWindowTitle("Add a pet")
        self.setMinimumSize(760, 480)
        self.resize(880, 660)
        self.setAcceptDrops(True)
        self.path: Path | None = None
        self.draft: Draft | None = None
        self.bench: Path | None = None             # the folder with the pet as it looks now
        self.is_pack = False
        self.work = Work()
        self.work.dropped = self.sweep
        self.later = QTimer(self, singleShot=True, interval=250, timeout=self.rebuild)
        self.pages = QStackedWidget()
        self.pages.addWidget(self.make_drop_page())
        self.pages.addWidget(self.make_form_page())
        page = QVBoxLayout(self)
        page.setContentsMargins(0, 0, 0, 0)
        page.addWidget(self.pages)
        for keys in (QKeySequence.StandardKey.Close, "Esc"):
            QShortcut(QKeySequence(keys), self, self.close)
        self.setStyleSheet(self.sheet())
        self.start_over()

    @staticmethod
    def sheet() -> str:
        c = theme.colours()
        return theme.sheet() + f"""
        QWidget#side {{ background: {c['side']}; }}
        QToolButton {{ background: {c['button']}; color: {c['text']}; border: 2px solid transparent; border-radius: 3px; padding: 6px 0 4px; }}
        QToolButton:hover {{ border-color: {c['line']}; }}
        QToolButton:checked {{ border-color: {theme.RED}; }}
        QToolButton:focus {{ border-color: {c['link']}; }}
        QPushButton#quiet {{ background: transparent; color: {c['link']}; padding: 4px 6px; text-decoration: underline; }}
        QPushButton#quiet:focus {{ border-color: {c['link']}; }}"""

    # the two pages
    def make_drop_page(self) -> QWidget:
        w, both = QWidget(), QHBoxLayout()
        w.setLayout(both)
        both.setContentsMargins(0, 0, 0, 0)
        both.setSpacing(0)
        left = QVBoxLayout()
        left.setContentsMargins(32, 28, 32, 28)
        self.drop = QFrame(objectName="drop")
        self.drop_room = QVBoxLayout(self.drop)
        self.drop_room.setContentsMargins(32, 24, 32, 24)
        left.addWidget(self.drop)
        side = QWidget(objectName="side")
        side.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        inside = QVBoxLayout(side)
        inside.setContentsMargins(32, 28, 32, 28)
        self.side_word = QLabel(objectName="hint", font=theme.font(14), wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        inside.addWidget(self.side_word, alignment=Qt.AlignmentFlag.AlignVCenter)
        both.addLayout(left, 1)
        both.addWidget(side, 1)
        self.inside: QWidget | None = None
        return w

    def fill_drop(self, w: QWidget) -> None:
        if self.inside:
            self.inside.hide()
            self.drop_room.removeWidget(self.inside)
            self.inside.deleteLater()
        self.inside = w
        self.drop_room.addWidget(w)

    def welcome(self) -> QWidget:
        w, col, row = QWidget(), QVBoxLayout(), QHBoxLayout()
        w.setLayout(col)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(12)
        col.addStretch()
        col.addWidget(QLabel("Drop a pack here", font=theme.font(17, QFont.Weight.DemiBold)))
        col.addWidget(QLabel("Shimeji zip or folder, GIF, sprite sheet or picture.", objectName="hint", font=theme.font(14), wordWrap=True))
        for text, name, do in (("Choose a file", "main", self.choose_file), ("Choose a folder", "", self.choose_folder)):
            b = QPushButton(text, objectName=name, font=theme.font(14, QFont.Weight.DemiBold))
            b.clicked.connect(lambda _=False, do=do: do())
            row.addWidget(b)
        row.addStretch()
        col.addLayout(row)
        col.addStretch()
        return w

    def make_form_page(self) -> QWidget:
        w, both = QWidget(), QHBoxLayout()
        w.setLayout(both)
        both.setContentsMargins(0, 0, 0, 0)
        both.setSpacing(0)
        side = QWidget(objectName="side")
        side.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        side.setFixedWidth(340)
        left = QVBoxLayout(side)
        left.setContentsMargins(20, 24, 20, 20)
        self.preview = Preview()
        self.turn = QPushButton("Turn it around", font=theme.font(14))
        self.turn.setToolTip("For a pet that walks backwards")
        self.turn.clicked.connect(self.turn_around)
        left.addStretch()
        left.addWidget(self.preview, alignment=Qt.AlignmentFlag.AlignHCenter)
        left.addWidget(self.turn, alignment=Qt.AlignmentFlag.AlignHCenter)
        left.addStretch()

        self.form = form = QWidget(objectName="form")
        col = QVBoxLayout(form)
        col.setContentsMargins(40, 28, 40, 20)
        col.setSpacing(8)
        self.which_title, self.which = heading("Which one?"), QComboBox()
        self.which.activated.connect(lambda _: self.open(self.path, self.which.currentData()))
        col.addWidget(self.which_title)
        col.addWidget(self.which, alignment=Qt.AlignmentFlag.AlignLeft)
        self.name = QLineEdit(maxLength=28, font=theme.font(14))
        self.name.setFixedWidth(280)
        self.name.setAccessibleName("Name")
        self.name.textChanged.connect(lambda _: self.relabel())
        col.addWidget(heading("Name"))
        col.addWidget(self.name)
        col.addSpacing(12)
        col.addWidget(heading("What it can do"))
        self.moves, self.move_group = QGridLayout(), QButtonGroup(self)
        self.moves.setSpacing(8)
        self.move_group.buttonClicked.connect(lambda b: self.preview.play(b.property("move")))
        grid = QHBoxLayout()
        grid.addLayout(self.moves)
        grid.addStretch()
        col.addLayout(grid)
        self.found = hint()
        col.addWidget(self.found)

        self.cutting = QWidget()
        cut = QHBoxLayout(self.cutting)
        cut.setContentsMargins(0, 4, 0, 0)
        self.cols, self.rows = QSpinBox(minimum=1, maximum=40), QSpinBox(minimum=1, maximum=40)
        for text, spin in (("Pictures across", self.cols), ("Rows", self.rows)):
            cut.addWidget(QLabel(text, font=theme.font(14)))
            cut.addWidget(spin)
            cut.addSpacing(12)
            spin.setAccessibleName(text)
            spin.valueChanged.connect(lambda _: self.recut())
        cut.addStretch()
        self.is_sheet = QPushButton("This is a sprite sheet", objectName="quiet", font=theme.font(13))
        self.is_sheet.clicked.connect(self.show_cutting)
        col.addWidget(self.is_sheet, alignment=Qt.AlignmentFlag.AlignLeft)
        col.addWidget(self.cutting)
        self.parts, self.part_box = QGridLayout(), QWidget()
        self.part_box.setLayout(self.parts)
        self.parts.setContentsMargins(0, 4, 0, 0)
        self.parts.setColumnStretch(2, 1)
        col.addWidget(self.part_box)

        self.asking = QWidget()
        ask = QVBoxLayout(self.asking)
        ask.setContentsMargins(0, 12, 0, 0)
        ask.setSpacing(6)
        ask.addWidget(heading("Label inks"))
        row, self.inks = QHBoxLayout(), QButtonGroup(self)
        row.setSpacing(4)
        for ink in labels.CHOICES:
            b = Ink(ink)
            self.inks.addButton(b)
            row.addWidget(b)
        row.addStretch()
        self.inks.buttonClicked.connect(lambda _: self.relabel())
        ask.addLayout(row)
        ask.addSpacing(10)
        ask.addWidget(heading("Who made this character?"))
        self.owners = QButtonGroup(self)
        for owner, text in OWNERS.items():
            b = QRadioButton(text, font=theme.font(14))
            b.setProperty("owner", owner)
            self.owners.addButton(b)
            ask.addWidget(b)
        self.owners.buttonClicked.connect(lambda _: self.relabel())
        self.artist = QLineEdit(maxLength=60, font=theme.font(14), placeholderText="Artist's name, if you know it")
        self.artist.setFixedWidth(280)
        self.artist.setAccessibleName("Artist's name")
        ask.addWidget(self.artist)
        col.addWidget(self.asking)
        self.credit = hint()
        col.addWidget(self.credit)
        col.addStretch()
        for part in (self.asking, self.cutting, self.part_box):          # scroll when it's tight, never squash
            part.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        for child in form.findChildren(QWidget):
            child.setAttribute(Qt.WidgetAttribute.WA_LayoutUsesWidgetRect)   # Mac otherwise shifts some by 2 points

        self.scroll = QScrollArea(widgetResizable=True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setWidget(form)
        self.go = QPushButton("Put it on the shelf", objectName="main", font=theme.font(14, QFont.Weight.DemiBold))
        self.go.clicked.connect(self.finish)
        other = QPushButton("Choose another file", font=theme.font(14))
        other.clicked.connect(self.start_over)
        end = QHBoxLayout()
        end.setContentsMargins(40, 12, 40, 20)
        end.setSpacing(10)
        end.addWidget(self.go)
        end.addWidget(other)
        end.addStretch()
        right = QVBoxLayout()
        right.setSpacing(0)
        right.addWidget(self.scroll, 1)
        right.addLayout(end)
        both.addWidget(side)
        both.addLayout(right, 1)
        return w

    # getting a file
    def start_over(self) -> None:
        self.work.forget()
        self.fill_drop(self.welcome())
        self.side_word.setText("The pet appears here, with the name of the person who made it.")
        self.pages.setCurrentIndex(0)

    def choose_file(self) -> None:
        file, _ = QFileDialog.getOpenFileName(self, "Choose a file", str(Path.home() / "Downloads"),
                                              "Pets and pictures (*.zip *.petpack *.png *.apng *.gif *.webp *.jpg *.jpeg *.bmp)")
        if file:
            self.open(Path(file))

    def choose_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Choose a folder", str(Path.home() / "Downloads"))
        if folder:
            self.open(Path(folder))

    def open(self, path: Path, which: str = "") -> None:
        """Read it and build it, beside the window."""
        self.path = path
        self.go.setEnabled(False)
        if self.pages.currentIndex() == 0:
            self.side_word.setText(f"Looking inside {path.name}")

        def look() -> tuple[bool, Draft | None, Path]:
            bench = self.library.bench()
            try:
                if is_pack(path):
                    unpack(path, bench)
                    return True, None, bench
                found = drafts.read(path, which)
                build(found, bench, {"name": found.name})
                return False, found, bench
            except BaseException:
                shutil.rmtree(bench, ignore_errors=True)
                raise
        self.work.start(look, self.opened)

    def opened(self, result, wrong: Exception | None) -> None:
        if wrong:
            title, text = (wrong.title, wrong.text) if isinstance(wrong, Problem) else \
                (f"{self.path.name} can't be used", "Something in it isn't as it should be. Try another copy. Nothing else changed.")
            self.fill_drop(Notice(still(self.library.entries["tabby"].folder / "big.webp"), title, text,
                                  [("Choose a file", self.choose_file)], ghost=True))
            self.side_word.setText("The pet appears here, with the name of the person who made it.")
            self.pages.setCurrentIndex(0)
            return
        self.is_pack, self.draft, bench = result
        self.use(bench)
        pet = self.preview.pet
        self.name.setText(pet.name)
        self.artist.setText(pet.artist)
        ink = pet.ink if self.is_pack and pet.ink in labels.CHOICES else list(labels.CHOICES)[len(self.library.entries) % len(labels.CHOICES)]
        next(b for b in self.inks.buttons() if b.ink == ink).setChecked(True)
        owner = "other" if self.draft and self.draft.kind == "shimeji" else "mine"
        next(b for b in self.owners.buttons() if b.property("owner") == owner).setChecked(True)
        several = self.draft.others if self.draft else []
        self.which.clear()
        for folder in several:
            self.which.addItem(drafts.nice_name(folder.rsplit("/", 1)[-1]), folder)
        if several:
            now = next((i for i, f in enumerate(several) if drafts.nice_name(f.rsplit("/", 1)[-1]) == self.draft.name), 0)
            self.which.setCurrentIndex(now)
        for w in (self.which, self.which_title):
            w.setVisible(bool(several))
        for w in (self.asking, self.turn):
            w.setVisible(not self.is_pack)
        shared = pet.owner != "other"
        self.credit.setText("" if not self.is_pack else f"Made by {pet.artist or 'someone who left no name'}. "
                            + ("You can share it too." if shared else "Sharing is off. It stays on this computer."))
        self.credit.setVisible(self.is_pack)
        self.show_parts()
        self.relabel()
        self.scroll.verticalScrollBar().setValue(0)
        self.pages.setCurrentIndex(1)
        self.settle()
        self.name.setFocus()
        self.name.selectAll()

    def use(self, bench: Path) -> None:
        """Show a freshly built pet, and throw away the one before it."""
        old, self.bench = self.bench, bench
        chosen = self.move_group.checkedButton()
        move = chosen.property("move") if chosen else "idle"
        pet = load_pet(bench, "new")
        self.preview.show_pet(pet, move if move in pet.clips else "idle")
        self.sweep(old)
        self.show_moves(pet)
        self.go.setEnabled(True)

    @staticmethod
    def sweep(left) -> None:
        folder = left[-1] if isinstance(left, tuple) else left
        if folder:
            shutil.rmtree(folder, ignore_errors=True)

    # fixing anything unclear
    def show_moves(self, pet: PetFiles) -> None:
        for b in self.move_group.buttons():
            self.move_group.removeButton(b)
            self.moves.removeWidget(b)
            b.hide()
            b.deleteLater()
        ratio = self.devicePixelRatioF()
        (w, h), sheet, idle = pet.cell, self.preview.sheet, pet.clips["idle"]
        for i, move in enumerate(m for m in MOVES if m in pet.clips):
            c = pet.clips[move]
            n = c.first + len(c.ms) // 3
            high = min(h, round(max(c.ground - c.top, idle.ground - idle.top) * 1.08))      # all to the same scale
            wide = min(w, round(high * 1.45))
            at = max(0, min(h - high, c.ground + 2 - high))
            one = sheet.copy(n % pet.columns * w + (w - wide) // 2, n // pet.columns * h + at, wide, high)
            one = one.scaled(QSize(round(64 * ratio), round(44 * ratio)), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            one.setDevicePixelRatio(ratio)
            b = QToolButton(checkable=True, text=MOVES[move], font=theme.font(13), icon=QIcon(one), iconSize=QSize(64, 44))
            b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            b.setFixedSize(82, 76)
            b.setProperty("move", move)
            b.setChecked(move == self.preview.player.name)
            self.move_group.addButton(b)
            self.moves.addWidget(b, i // 5, i % 5)
        if self.draft:
            real = [MOVES[m].lower() for m in MOVES if m in self.draft.clips()]
            text = f"In the file: {', '.join(real)}. " + ("The rest are made from those." if len(real) < len(pet.clips) else "")
            if self.draft.missing:
                text += f" {self.draft.missing} picture{'s' if self.draft.missing > 1 else ''} named in its settings {'are' if self.draft.missing > 1 else 'is'} missing."
            self.found.setText(text)
        self.found.setVisible(bool(self.draft))

    def show_parts(self) -> None:
        d = self.draft
        sheet = d is not None and d.kind == "sheet"
        cut_up = sheet and d.grid != (1, 1)
        self.is_sheet.setVisible(sheet and not cut_up)
        self.cutting.setVisible(cut_up)
        if sheet:
            for spin, n in zip((self.cols, self.rows), d.grid):
                spin.blockSignals(True)
                spin.setValue(n)
                spin.blockSignals(False)
        while (item := self.parts.takeAt(0)) is not None:
            item.widget().hide()
            item.widget().deleteLater()
        show = d is not None and d.kind != "shimeji" and len(d.parts) > 1
        self.part_box.setVisible(show)
        if show:
            self.parts.addWidget(hint("What is it doing in each one?"), 0, 0, 1, 3)
            for i, part in enumerate(d.parts):
                pick = QComboBox()
                pick.setAccessibleName(f"What {part.title} shows")
                pick.addItem("Not used", "")
                for move, text in MOVES.items():
                    pick.addItem(text, move)
                pick.setCurrentIndex(max(0, pick.findData(part.move)))
                pick.activated.connect(lambda _, part=part, pick=pick: self.set_move(part, pick.currentData()))
                self.parts.addWidget(QLabel(part.title[:36], font=theme.font(14), textFormat=Qt.TextFormat.PlainText), i + 1, 0)
                self.parts.addWidget(pick, i + 1, 1)

    def set_move(self, part, move: str) -> None:
        for p in self.draft.parts:
            if p is not part and move and p.move == move:
                p.move = ""                        # each move comes from one place
        part.move = move
        self.show_parts()
        self.later.start()

    def show_cutting(self) -> None:
        self.is_sheet.hide()
        self.cutting.show()
        self.cols.setFocus()

    def recut(self) -> None:
        self.draft.recut(self.cols.value(), self.rows.value())
        shown = self.cutting.isVisible()
        self.show_parts()
        self.is_sheet.setVisible(not shown)
        self.cutting.setVisible(shown)
        self.later.start()

    def turn_around(self) -> None:
        self.draft.faces_left = not self.draft.faces_left
        self.rebuild()

    def rebuild(self) -> None:
        self.go.setEnabled(False)
        now = replace(self.draft, parts=[replace(p) for p in self.draft.parts])

        def make() -> Path:
            bench = self.library.bench()
            try:
                build(now, bench, {"name": now.name})
            except BaseException:
                shutil.rmtree(bench, ignore_errors=True)
                raise
            return bench
        self.work.start(make, self.rebuilt)

    def rebuilt(self, bench, wrong: Exception | None) -> None:
        if wrong:
            self.found.setText("That doesn't make a pet. Try other numbers.")
        else:
            self.use(bench)

    # the label
    @property
    def ink(self) -> str:
        b = self.inks.checkedButton()
        return b.ink if b else "teal"

    @property
    def owner(self) -> str:
        if self.is_pack:
            return "other" if self.preview.pet.owner == "other" else "free"
        b = self.owners.checkedButton()
        return b.property("owner") if b else "other"

    def relabel(self) -> None:
        v = self.preview
        v.name, v.ink, v.home = self.name.text().strip(), self.ink, self.owner == "other"
        v.shape = labels.SHAPES[len(self.library.entries) % 4]
        self.artist.setVisible(self.owner != "mine")
        self.settle()
        v.update()

    def settle(self) -> None:
        """Parts that changed while out of sight keep their old height until told."""
        for part in (self.asking, self.cutting, self.part_box):
            part.layout().invalidate()
            part.layout().activate()
            part.updateGeometry()

    def finish(self) -> None:
        if not self.bench:
            return
        artist = "" if self.owner == "mine" else self.artist.text()
        pet_id = self.library.keep(self.bench, self.name.text(), self.ink, self.owner, artist)
        self.bench = None
        self.close()
        self.added(pet_id)

    # dropping files, closing, dark mode
    def hover(self, over: bool) -> None:
        self.drop.setProperty("over", "true" if over else "false")
        self.drop.style().polish(self.drop)

    def dragEnterEvent(self, e) -> None:
        if e.mimeData().hasUrls() and e.mimeData().urls()[0].isLocalFile():
            e.acceptProposedAction()
            self.hover(True)

    def dragLeaveEvent(self, _event) -> None:
        self.hover(False)

    def dropEvent(self, e) -> None:
        self.hover(False)
        e.acceptProposedAction()
        self.open(Path(e.mimeData().urls()[0].toLocalFile()))

    def closeEvent(self, e) -> None:
        self.start_over()
        self.preview.clock.stop()
        self.sweep(self.bench)
        self.bench = None
        super().closeEvent(e)

    def changeEvent(self, e) -> None:
        if e.type() == QEvent.Type.ThemeChange:
            self.setStyleSheet(self.sheet())
        super().changeEvent(e)
