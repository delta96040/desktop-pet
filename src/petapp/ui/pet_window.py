"""The see-through window a pet lives in. Only the visible pet takes the mouse."""
import math
import time
from collections.abc import Callable

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt, QTimer
from PySide6.QtGui import QCursor, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QWidget

from petapp import paths
from petapp.engine.body import SOFT
from petapp.engine.brain import LEVELS
from petapp.engine.pet import Pet
from petapp.pets.loader import PetFiles
from petapp.platform import system
from petapp.platform.base import Item
from petapp.ui.match import draw_cup
from petapp.ui.menus import show_menu

MARGIN = 34        # room to swing and squash
OVERLAP = 1.0      # feet cover the edge slightly, so there is never a gap
CLICK_TIME, CLICK_MOVE = 0.35, 5


class PetWindow(QWidget):
    def __init__(self, files: PetFiles, pet: Pet, send_home: Callable[[], None],
                 level_changed: Callable[[str], None], extra_items: Callable[[], list[Item]] = list,
                 own_items: Callable[[], list[Item]] = list) -> None:
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
                         | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.NoDropShadowWindowHint
                         | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
        self.setAccessibleName(files.name)
        self.files, self.pet, self.send_home, self.level_changed = files, pet, send_home, level_changed
        self.load()
        self.measure()
        self.extra_items, self.own_items = extra_items, own_items      # focus at the top of its menu, its settings lower down
        self.sounds = False
        pet.brain.pointer = self.pointer
        self.moved: Callable[[], None] | None = None          # tells the sign to come along
        self.passing: bool | None = None
        self.press: tuple[float, QPointF, float, float] | None = None
        self.drawn: tuple | None = None
        self.last = time.perf_counter()
        self.clock = QTimer(self, singleShot=True, timeout=self.beat)
        self.clock.setTimerType(Qt.TimerType.PreciseTimer)
        self.mouse = QTimer(self, interval=50, timeout=self.check_pointer)

    def load(self) -> None:
        self.image = QImage(str(self.files.sheet)).convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
        self.sheet = QPixmap.fromImage(self.image)

    def dress(self, files: PetFiles) -> None:
        """The same pet in another look, carrying on with what it was doing."""
        self.files = files
        self.load()
        self.pet.wear(files.clips)
        self.reshape(files)
        self.update()

    def measure(self) -> None:
        self.wide, self.tall = (v * self.files.points for v in self.files.cell)
        self.setFixedSize(math.ceil(self.wide) + 2 * MARGIN, math.ceil(self.tall) + 2 * MARGIN)

    def reshape(self, files: PetFiles) -> None:
        """The same pet in another size."""
        self.files = files
        self.measure()
        self.pet.set_size(files.half, files.tall, files.reach, files.hang_length)
        self.drawn = None
        self.wake()

    def pointer(self) -> float | None:
        """How far your pointer is to the right of this pet, if it's on the same screen."""
        at, b = QCursor.pos(), self.pet.body
        return at.x() - b.x if self.pet.world.screen_at(b.x, b.y - 1).holds(at.x(), at.y()) else None

    def sound(self, name: str) -> None:
        if self.sounds:
            system.play(paths.resources() / "sounds" / f"{name}.wav")

    # life
    def appear(self) -> None:
        self.place()
        self.show()
        system.float_on_top(int(self.winId()))
        self.passing = None
        self.last = time.perf_counter()
        self.mouse.start()
        self.beat()

    def vanish(self) -> None:
        self.clock.stop()
        self.mouse.stop()
        self.press = None
        self.hide()

    def beat(self) -> None:
        now = time.perf_counter()
        was, fell = self.pet.body.state, self.pet.body.vy
        self.pet.tick(now - self.last, now)
        self.last = now
        if was == "air" and self.pet.body.state == "ground" and fell > SOFT:
            self.sound("land")
        self.place()
        if self.moved:
            self.moved()
        look = (self.pet.player.picture, self.pet.flip, self.pet.shape, round(self.pet.swing, 1), self.pet.mood)
        if look != self.drawn:
            self.drawn = look
            self.update()
        self.clock.start(max(1, round(self.pet.wait * 1000)))

    def wake(self) -> None:
        """Something changed, so don't wait for the next beat."""
        if self.isVisible():
            self.beat()

    # drawing
    def feet(self) -> QPointF:
        """Where the ground is inside this window."""
        return QPointF(self.width() / 2, MARGIN + self.pet.player.clip.ground * self.files.points - OVERLAP)

    def place(self) -> None:
        f, b = self.feet(), self.pet.body
        at = QPoint(round(b.x - f.x()), round(b.y - f.y()))
        if at != self.pos():
            self.move(at)

    def head(self) -> float:
        """Top of the pet on the screen."""
        c = self.pet.player.clip
        return self.pet.body.y - (c.ground - c.top) * self.files.points

    def picture_rect(self) -> QRect:
        w, h = self.files.cell
        n = self.pet.player.picture
        return QRect(n % self.files.columns * w, n // self.files.columns * h, w, h)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        p.fillRect(self.rect(), Qt.GlobalColor.transparent)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        f = self.feet()
        if self.pet.mood == "break" and self.pet.body.state == "ground":
            draw_cup(p, f.x() + self.pet.body.half + 8, f.y() + 1)
        if self.pet.body.state == "held":           # swings from the scruff of its neck
            grip = QPointF(f.x(), MARGIN + self.tall * 0.3)
            p.translate(grip)
            p.rotate(self.pet.swing)
            p.translate(-grip)
        sx, sy = self.pet.shape
        p.translate(f)
        p.scale(-sx if self.pet.flip else sx, sy)
        p.translate(-f)
        p.drawPixmap(QRectF((self.width() - self.wide) / 2, MARGIN, self.wide, self.tall),
                     self.sheet, QRectF(self.picture_rect()))

    # the mouse
    def solid(self, at: QPoint) -> bool:
        x, y = at.x() - (self.width() - self.wide) / 2, at.y() - MARGIN
        if not (0 <= x < self.wide and 0 <= y < self.tall):
            return False
        if self.pet.flip:
            x = self.wide - x
        r, k = self.picture_rect(), self.files.points
        px = min(r.right(), r.x() + int(x / k))
        return self.image.pixelColor(px, min(r.bottom(), r.y() + int(y / k))).alpha() > 40

    def check_pointer(self) -> None:
        through = self.press is None and not self.solid(QCursor.pos() - self.pos())
        if through != self.passing:
            self.passing = through
            system.pass_clicks(int(self.winId()), through)

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.MouseButton.LeftButton:
            b = self.pet.body
            self.press = (time.perf_counter(), e.globalPosition(), b.x, b.y)

    def mouseMoveEvent(self, e) -> None:
        if self.press is None:
            return
        _, start, x, y = self.press
        moved, now = e.globalPosition() - start, time.perf_counter()
        if self.pet.body.state != "held":
            if moved.manhattanLength() < CLICK_MOVE:
                return
            self.pet.grab(now)
            self.sound("up")
        self.pet.drag(x + moved.x(), y + moved.y(), now)
        self.wake()

    def mouseReleaseEvent(self, e) -> None:
        if e.button() != Qt.MouseButton.LeftButton or self.press is None:
            return
        began, now, self.press = self.press[0], time.perf_counter(), None
        if self.pet.body.state == "held":
            self.pet.release(now)
        elif now - began < CLICK_TIME:
            self.pet.stroke()
            self.sound("cheer")
        self.wake()

    def contextMenuEvent(self, e) -> None:
        def level(name: str) -> Item:
            def pick() -> None:
                self.pet.brain.set_level(name)
                self.level_changed(name)
                self.wake()
            return Item(name, pick, ticked=self.pet.brain.level == name)

        show_menu(self, [*self.extra_items(), Item("How lively"), *map(level, LEVELS), Item(),
                         *self.own_items(), Item("Send home", self.send_home)], e.globalPos())
        self.last = time.perf_counter()
