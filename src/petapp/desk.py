"""Focus sessions, reminders and messages, shown one at a time by a pet."""
import time
from collections.abc import Callable
from datetime import date, datetime

from PySide6.QtCore import QLocale, QTime

from petapp.engine.quiet import Signals, Verdict
from petapp.features.alarms import Alarms
from petapp.features.chatter import Chatter
from petapp.features.focus import BREAK, Focus, clock
from petapp.features.messages import Inbox, Message, result, tidy
from petapp.features.nudges import Nudges
from petapp.ui.pet_window import PetWindow
from petapp.ui.sign import Show, Sign

LOOKING = 30.0         # touched something this recently, so probably at the screen
PAUSE = 2.0            # a natural pause: hands still for this long
RINGS, RING_EVERY = 12, 5.0    # how often an alarm sounds, and the seconds between
HERE = 60.0            # touched within this many seconds, so remarks are worth making


class Desk:
    def __init__(self, saved_focus: object, saved_nudges: object, pets: Callable[[], dict[str, PetWindow]],
                 changed: Callable[[], None], open_focus: Callable[[], None],
                 remarks: Callable[[], dict[str, tuple[float, tuple[str, ...]]]] = dict,
                 saved_alarms: object = None, ring: Callable[[], None] = lambda: None) -> None:
        self.focus, self.nudges, self.inbox = Focus(saved_focus), Nudges(saved_nudges), Inbox()
        self.pets, self.changed, self.open_focus = pets, changed, open_focus
        self.remarks, self.chatter = remarks, Chatter()
        self.alarms, self.ring = Alarms(saved_alarms), ring
        self.rung, self.ring_at = 0, 0.0
        self.sign = Sign(self.clicked)
        self.now_showing: Message | None = None
        self.age, self.break_until, self.flicker = 0.0, 0.0, False
        self.holder: PetWindow | None = None

    # who does what
    def speaker(self) -> PetWindow | None:
        out, showing = self.pets(), self.now_showing
        if showing and showing.pet in out and not self.focus.running:
            return out[showing.pet]
        return out.get(self.focus.pet) or next(iter(out.values()), None)

    def mood(self, pet_id: str, usual: str, now: float) -> str:
        if usual == "away":
            return usual
        if self.focus.running:
            return "focus"
        if now < self.break_until and pet_id == self.focus.pet:
            return "break"
        return usual

    @property
    def breaks_through(self) -> bool:
        """You asked for the timer, so its end is shown even over a full-screen app."""
        waiting = [self.now_showing, *self.inbox.waiting]
        return any(m and m.kind == "break" for m in waiting)

    @property
    def ringing(self) -> bool:
        """An alarm is up or about to be. It gets through everything, because you set it."""
        return any(m and m.kind == "alarm" for m in (self.now_showing, *self.inbox.waiting))

    # focus
    def start_focus(self, minutes: int, pet_id: str = "") -> None:
        self.close(seen=True)
        self.break_until = 0.0
        self.focus.start(minutes, pet_id or next(iter(self.pets()), ""), time.time())
        self.changed()

    def stop_focus(self) -> None:
        self.focus.stop(time.time())
        self.hide()
        self.changed()

    # messages
    def heard(self, message: dict) -> None:
        """From the `pet` command."""
        if message.get("do") == "done":
            self.inbox.add(result(message.get("ok") is True, message.get("text", "")))
        elif message.get("do") == "say":
            self.inbox.add(Message("say", tidy(message.get("text", "")), secs=30))

    # time passing
    def tick(self, dt: float, seen: Signals, verdict: Verdict, now: float) -> None:
        ended = self.focus.finished(now)
        if ended:
            self.hide()
            if ended == "now":
                self.break_until = now + BREAK
                self.inbox.waiting.insert(0, Message("break", "Break time. Five minutes.", secs=60))
            self.changed()
        for a in self.alarms.ringing(datetime.fromtimestamp(now)):
            at = QLocale().toString(QTime.fromString(a.at, "HH:mm"), QLocale.FormatType.ShortFormat)
            self.inbox.waiting.insert(0, Message("alarm", tidy(f"{at}  {a.text}") if a.text else f"It's {at}", button="Snooze", secs=300, about=a))
            self.changed()
        self.nudges.tick(dt, seen.idle)
        if verdict.hidden or self.speaker() is None:
            self.hide()
            return
        if self.ringing:
            self.sound_alarm(dt, seen, now)
            return
        if self.focus.running:
            self.flicker = not self.flicker and not self.speaker().pet.calm_motion
            self.put_up(Show(clock(self.focus.left(now)), match=self.focus.burnt(now), flicker=self.flicker))
            return
        if self.now_showing:
            self.age += dt if seen.idle < LOOKING else 0.0
            if self.age >= self.now_showing.secs:
                self.close(seen=False)
        remark = self.remark(dt, seen, verdict, now)
        if self.now_showing is None:
            self.now_showing, self.age = self.inbox.next() or self.nudge(seen, verdict, now) or remark, 0.0
            if self.now_showing and (self.now_showing.mark == "tick" or self.now_showing.kind == "break"):
                self.speaker().pet.cheer(2.1)
                self.speaker().wake()
        if m := self.now_showing:
            self.put_up(Show(m.text, m.mark, m.button))

    def sound_alarm(self, dt: float, seen: Signals, now: float) -> None:
        if not (self.now_showing and self.now_showing.kind == "alarm"):
            self.close(seen=True)
            first = next(m for m in self.inbox.waiting if m.kind == "alarm")
            self.inbox.waiting.remove(first)
            self.now_showing, self.age, self.rung, self.ring_at = first, 0.0, 0, 0.0
            self.speaker().pet.cheer(4.2)
            self.speaker().wake()
        self.age += dt if seen.idle < LOOKING else 0.0
        if self.age >= self.now_showing.secs:
            self.close(seen=False)
            return
        if self.alarms.sound and self.rung < RINGS and not 0 <= now - self.ring_at < RING_EVERY:
            self.rung, self.ring_at = self.rung + 1, now
            self.ring()
        self.put_up(Show(self.now_showing.text, button=self.now_showing.button))

    def nudge(self, seen: Signals, verdict: Verdict, now: float) -> Message | None:
        if verdict.mood or seen.idle < PAUSE or now < self.break_until:
            return None
        kind = self.nudges.due(now, date.today().isoformat())
        return Message("nudge", self.nudges.show(kind, now), button="Not today") if kind else None

    def remark(self, dt: float, seen: Signals, verdict: Verdict, now: float) -> Message | None:
        """A pet says something by itself, only in a quiet moment with nothing else to show."""
        may = not (verdict.mood or self.now_showing or self.inbox.waiting or now < self.break_until) and seen.idle >= PAUSE
        said = self.chatter.due(dt if seen.idle < HERE else 0.0, self.remarks(), may)
        return Message("chat", said[1], secs=7, pet=said[0]) if said else None

    # the sign
    def put_up(self, what: Show) -> None:
        holder = self.speaker()
        if holder is not self.holder:
            self.let_go()
            self.holder, holder.moved = holder, self.follow
        self.sign.show_this(what)
        self.follow()

    def follow(self) -> None:
        if self.holder:
            pet = self.holder.pet
            self.sign.follow(pet.body.x, self.holder.head(), pet.body.half, pet.world.screen_at(pet.body.x, pet.body.y - 1))

    def let_go(self) -> None:
        if self.holder:
            self.holder.moved = None
        self.holder = None

    def hide(self) -> None:
        self.sign.hide()
        self.let_go()

    def close(self, seen: bool) -> None:
        if self.now_showing and self.now_showing.kind == "nudge":
            self.nudges.answered(seen, date.today().isoformat())
        self.now_showing = None
        self.hide()

    def clicked(self, button: bool) -> None:
        showing = self.now_showing
        if showing and showing.kind == "alarm":
            if button:
                self.alarms.snooze(showing.about, datetime.fromtimestamp(time.time()))
            self.close(seen=True)
            return
        if self.focus.running:
            self.open_focus()
            return
        if button:
            self.nudges.not_today(date.today().isoformat())
        self.close(seen=True)
        self.changed()
