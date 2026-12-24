"""Runs slow work beside the window, so it never freezes. Only the newest answer counts."""
import threading
from collections.abc import Callable

from PySide6.QtCore import QObject, Signal


class Work(QObject):
    done = Signal(int, object, object)            # which job, its result, what went wrong

    def __init__(self) -> None:
        super().__init__()
        self.newest = 0
        self.after: Callable[[object, Exception | None], None] | None = None
        self.dropped: Callable[[object], None] = lambda _result: None
        self.done.connect(self.finish)

    def start(self, job: Callable[[], object], after: Callable[[object, Exception | None], None]) -> None:
        self.newest += 1
        self.after, mine = after, self.newest

        def run() -> None:
            result, wrong = None, None
            try:
                result = job()
            except Exception as e:                 # shown to the user by `after`
                wrong = e
            try:
                self.done.emit(mine, result, wrong)
            except RuntimeError:
                pass                               # the window closed meanwhile
        threading.Thread(target=run, daemon=True).start()

    def forget(self) -> None:
        self.newest += 1

    def finish(self, which: int, result: object, wrong: Exception | None) -> None:
        if which == self.newest and self.after:
            self.after(result, wrong)
        elif result is not None:
            self.dropped(result)
