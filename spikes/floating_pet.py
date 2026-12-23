"""Throwaway risk test: one pet that floats, lets clicks through and rides a window.

Mac and Windows. With no options it stands on the front window until you quit it from its menu.
"""
import argparse
import ctypes
import json
import os
import sys
import time
from pathlib import Path

from PySide6.QtCore import QPoint, QRect, Qt, QTimer
from PySide6.QtGui import QCursor, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QWidget

MAC = sys.platform == "darwin"
FRAME, VIEW = 256, 128  # pixels in the sheet, points on screen
CLIPS = {"idle": (0, 24, 262), "walk": (1, 12, 75), "sleep": (2, 12, 374)}  # row, frames, ms each
HERE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))

if MAC:
    import AppKit
    import objc
    import Quartz

    def windows() -> list[tuple[int, int, QRect]]:
        """Normal windows, front to back: (window id, process id, rectangle)."""
        found = Quartz.CGWindowListCopyWindowInfo(
            Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements, 0)
        out = []
        for w in found:
            b = w["kCGWindowBounds"]
            if w["kCGWindowLayer"] == 0 and w["kCGWindowAlpha"] > 0 and b["Width"] > 150 and b["Height"] > 80:
                out.append((w["kCGWindowNumber"], w["kCGWindowOwnerPID"],
                            QRect(int(b["X"]), int(b["Y"]), int(b["Width"]), int(b["Height"]))))
        return out

    def native(widget: QWidget):
        return objc.objc_object(c_void_p=ctypes.c_void_p(int(widget.winId()))).window()

    def float_on_top(widget: QWidget) -> None:
        w = native(widget)
        w.setLevel_(AppKit.NSStatusWindowLevel)
        w.setCollectionBehavior_(AppKit.NSWindowCollectionBehaviorCanJoinAllSpaces
                                 | AppKit.NSWindowCollectionBehaviorStationary
                                 | AppKit.NSWindowCollectionBehaviorIgnoresCycle)
        w.setHidesOnDeactivate_(False)
        w.setHasShadow_(False)

    def pass_clicks(widget: QWidget, on: bool) -> None:
        native(widget).setIgnoresMouseEvents_(on)

    def button_down() -> bool:
        return bool(AppKit.NSEvent.pressedMouseButtons() & 1)
else:
    from ctypes import wintypes

    user32, dwm = ctypes.windll.user32, ctypes.windll.dwmapi
    user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
    user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
    dwm.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
    EnumProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [EnumProc, wintypes.LPARAM]
    EXSTYLE, TRANSPARENT, NOACTIVATE, TOOL = -20, 0x20, 0x08000000, 0x80

    def to_points(r: wintypes.RECT) -> QRect:
        """Windows reports real pixels. Qt places windows in scaled points, per screen."""
        cx, cy = (r.left + r.right) // 2, (r.top + r.bottom) // 2
        for s in QApplication.screens():
            g, k = s.geometry(), s.devicePixelRatio()
            if g.x() <= cx < g.x() + g.width() * k and g.y() <= cy < g.y() + g.height() * k:
                return QRect(int(g.x() + (r.left - g.x()) / k), int(g.y() + (r.top - g.y()) / k),
                             int((r.right - r.left) / k), int((r.bottom - r.top) / k))
        return QRect(r.left, r.top, r.right - r.left, r.bottom - r.top)

    def windows() -> list[tuple[int, int, QRect]]:
        out = []

        def each(h, _):
            cloaked, r, pid = wintypes.DWORD(), wintypes.RECT(), wintypes.DWORD()
            if not user32.IsWindowVisible(h) or user32.IsIconic(h):
                return True
            dwm.DwmGetWindowAttribute(h, 14, ctypes.byref(cloaked), 4)
            if cloaked.value or user32.GetWindowLongPtrW(h, EXSTYLE) & TOOL or not user32.GetWindowTextLengthW(h):
                return True
            dwm.DwmGetWindowAttribute(h, 9, ctypes.byref(r), ctypes.sizeof(r))
            user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
            q = to_points(r)
            if q.width() > 150 and q.height() > 80:
                out.append((h, pid.value, q))
            return True

        user32.EnumWindows(EnumProc(each), 0)
        return out

    def float_on_top(widget: QWidget) -> None:
        h = int(widget.winId())
        user32.SetWindowLongPtrW(h, EXSTYLE, user32.GetWindowLongPtrW(h, EXSTYLE) | NOACTIVATE | TOOL)

    def pass_clicks(widget: QWidget, on: bool) -> None:
        h = int(widget.winId())
        style = user32.GetWindowLongPtrW(h, EXSTYLE)
        user32.SetWindowLongPtrW(h, EXSTYLE, style | TRANSPARENT if on else style & ~TRANSPARENT)

    def button_down() -> bool:
        return bool(user32.GetAsyncKeyState(1) & 0x8000)


class Pet(QWidget):
    def __init__(self, opts: argparse.Namespace) -> None:
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
                         | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.NoDropShadowWindowHint
                         | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
        self.setFixedSize(VIEW, VIEW)
        self.opts = opts
        self.image = QImage(str(HERE / "tabby.png"))
        self.sheet = QPixmap.fromImage(self.image)
        self.clip, self.frame, self.flip = "idle", 0, False
        self.passing, self.grab, self.host, self.host_rect = None, None, None, QRect()
        self.offset, self.step, self.moved_at = opts.offset, 0.0, 0.0
        self.alert, self.scanned, self.seen = False, 0.0, []
        self.feet = self.find_feet()

        self.anim = QTimer(self, timeout=self.next_frame)
        self.look = QTimer(self, timeout=self.follow)
        self.look.setTimerType(Qt.TimerType.PreciseTimer)
        self.mouse = QTimer(self, timeout=self.check_pointer, interval=50)
        self.set_clip(opts.clip)

    def start(self) -> None:
        self.show()
        float_on_top(self)
        self.check_pointer()
        self.follow()
        self.look.start(200)
        self.mouse.start()

    def find_feet(self) -> int:
        for y in range(FRAME - 1, 0, -1):
            if any(self.image.pixelColor(x, y).alpha() > 120 for x in range(FRAME)):
                return round((y + 1) * VIEW / FRAME)
        return VIEW

    # drawing
    def set_clip(self, name: str) -> None:
        self.clip, self.frame = name, 0
        self.anim.start(CLIPS[name][2])
        self.update()

    def next_frame(self) -> None:
        self.frame = (self.frame + 1) % CLIPS[self.clip][1]
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if self.flip:
            p.translate(VIEW, 0)
            p.scale(-1, 1)
        p.drawPixmap(QRect(0, 0, VIEW, VIEW), self.sheet,
                     QRect(self.frame * FRAME, CLIPS[self.clip][0] * FRAME, FRAME, FRAME))

    # click-through: only the visible pet takes the mouse
    def solid(self, at: QPoint) -> bool:
        if not self.rect().contains(at):
            return False
        x = VIEW - 1 - at.x() if self.flip else at.x()
        k = FRAME // VIEW
        return self.image.pixelColor(self.frame * FRAME + x * k,
                                     CLIPS[self.clip][0] * FRAME + at.y() * k).alpha() > 40

    def check_pointer(self) -> None:
        at = QPoint(*self.opts.pointer) if self.opts.pointer else QCursor.pos() - self.pos()
        through = self.grab is None and not self.solid(at)
        if through != self.passing:
            self.passing = through
            pass_clicks(self, through)
        # A window may be about to move, so watch closely from the moment the button goes down
        self.alert = self.opts.button or button_down()
        if self.alert and self.look.interval() > 8:
            self.look.start(8)

    # riding a window
    def follow(self) -> None:
        if self.grab is not None:
            return
        now = time.perf_counter()
        close = self.alert or now - self.moved_at < 0.4
        if close or now - self.scanned > 0.095:
            self.seen, self.scanned = windows(), now
        seen = [w for w in self.seen if w[1] != os.getpid() and w[2].top() > VIEW // 2]
        if self.opts.target:
            seen = [w for w in seen if w[1] == self.opts.target]
        host = next((w for w in seen if w[0] == self.host), None) or (seen[0] if seen else None)
        if host is None:
            return
        if host[2] != self.host_rect:
            self.host, self.host_rect, self.moved_at = host[0], host[2], now
        r = self.host_rect
        if self.clip == "walk":
            span = max(1, r.width() - VIEW)
            self.offset += (-1 if self.flip else 1) * 60 * (now - self.step if self.step else 0) / span
            if not 0 <= self.offset <= 1:
                self.offset, self.flip = min(1, max(0, self.offset)), not self.flip
        self.step = now
        self.move(r.left() + int(self.offset * (r.width() - VIEW)), r.top() - self.feet + 1)
        want = 8 if self.alert or now - self.moved_at < 0.4 else 33 if self.clip == "walk" else 200
        if self.look.interval() != want:
            self.look.setInterval(want)

    # pick up, drop, menu
    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.MouseButton.LeftButton:
            self.grab = e.position().toPoint()

    def mouseMoveEvent(self, e) -> None:
        if self.grab is not None:
            self.move(e.globalPosition().toPoint() - self.grab)

    def mouseReleaseEvent(self, _e) -> None:
        self.grab = None
        self.host_rect = QRect()

    def contextMenuEvent(self, e) -> None:
        m = QMenu(self)
        for name in CLIPS:
            m.addAction(name.capitalize(), lambda n=name: self.set_clip(n))
        m.addSeparator()
        m.addAction("Quit", QApplication.quit)
        m.exec(e.globalPos())


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--clip", default="idle", choices=CLIPS)
    a.add_argument("--target", type=int, help="ride only this process's window")
    a.add_argument("--seconds", type=float, help="quit after this long")
    a.add_argument("--log", help="write processor use here")
    a.add_argument("--pointer", type=lambda s: [int(v) for v in s.split(",")], help="pretend the pointer is here")
    a.add_argument("--button", action="store_true", help="pretend the mouse button is down")
    a.add_argument("--offset", type=float, default=0.5, help="where to stand, 0 to 1")
    opts = a.parse_args()
    app = QApplication(sys.argv[:1])
    app.setQuitOnLastWindowClosed(False)
    if MAC:
        AppKit.NSApp.setActivationPolicy_(AppKit.NSApplicationActivationPolicyAccessory)
    pet = Pet(opts)
    pet.start()
    if opts.log:
        began = [0.0, 0.0]
        QTimer.singleShot(2000, lambda: began.__setitem__(slice(None), [time.process_time(), time.perf_counter()]))

        def report() -> None:
            t = time.perf_counter()
            for _ in range(50):
                windows()
            each = (time.perf_counter() - t) / 50 * 1000
            Path(opts.log).write_text(json.dumps({"clip": opts.clip, "cpu_percent": cpu[0], "window_list_ms": round(each, 2)}))
            app.quit()

        cpu = [0.0]

        def stop() -> None:
            cpu[0] = round(100 * (time.process_time() - began[0]) / (time.perf_counter() - began[1]), 2)
            report()

        QTimer.singleShot(int(opts.seconds * 1000), stop)
    elif opts.seconds:
        QTimer.singleShot(int(opts.seconds * 1000), app.quit)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
