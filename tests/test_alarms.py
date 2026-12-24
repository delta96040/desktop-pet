"""Alarms, and reminders as often as you like."""
import time
from datetime import datetime, timedelta

import pytest
from PySide6.QtCore import QTime
from test_desk import clock, pass_time  # noqa: F401
from test_window import Easy, app  # noqa: F401

from petapp.features.alarms import Alarm, Alarms
from petapp.features.nudges import Nudges
from petapp.platform import system
from petapp.store import load

THU = datetime(2026, 12, 24, 9, 0)


@pytest.mark.parametrize("at,days,due", [
    ("09:30", "once", "2026-12-24T09:30:00"), ("08:00", "once", "2026-12-25T08:00:00"), ("09:00", "daily", "2026-12-25T09:00:00"),
    ("08:00", "weekdays", "2026-12-25T08:00:00"), ("10:00", "weekends", "2026-12-26T10:00:00")])
def test_the_next_time(at, days, due):
    a = Alarm(at, "", days)
    a.set_next(THU)
    assert a.due == due


def test_ringing_repeating_and_switching_off():
    a = Alarms()
    a.list = [Alarm("09:10", "Tea"), Alarm("09:10", "Walk", "weekdays"), Alarm("09:10", "Off", on=False)]
    assert a.ringing(THU) == []
    ring = a.ringing(THU + timedelta(minutes=10, seconds=1))
    assert [x.text for x in ring] == ["Tea", "Walk"] and not a.list[0].on and a.list[1].due.startswith("2026-12-25")
    a.snooze(ring[0], THU + timedelta(minutes=11))
    assert a.ringing(THU + timedelta(minutes=20)) == [] and a.ringing(THU + timedelta(minutes=21)) == [ring[0]]
    monday = THU + timedelta(days=4, hours=3)          # asleep over the weekend: hours late is no use
    assert a.ringing(monday) == [] and a.list[1].due.startswith("2026-12-29")


def test_a_missed_one_time_alarm_still_tells_you():
    a = Alarms({"list": [{"at": "09:10", "text": "Call", "days": "once", "on": True, "due": "2026-12-23T09:10:00"}]})
    assert [x.text for x in a.ringing(THU)] == ["Call"]


@pytest.mark.parametrize("bad", [None, 5, {}, {"list": 3}, {"list": [None, {"at": "25:00", "days": "once"}, {"at": "09:00", "days": "x"}, "a"]}])
def test_odd_saved_alarms(bad):
    assert Alarms(bad).list == []
    a = Alarms({"list": [{"at": "09:00", "days": "daily", "on": True, "due": "soon", "text": 7}]})
    assert a.ringing(THU) == [] and a.list[0].text == "7" and a.list[0].due


def ring_soon(app, clock, text="Tea"):
    alarm = Alarm("09:00", text, due=datetime.fromtimestamp(clock[0] + 5).isoformat())
    app.desk.alarms.list = [alarm]
    pass_time(app, clock, 1)
    pass_time(app, clock, 5)
    pass_time(app, clock, 1)
    return alarm


def test_an_alarm_on_the_real_sign(app, clock, monkeypatch):
    rings = []
    app.desk.ring = lambda: rings.append(1)
    alarm = ring_soon(app, clock)
    sign = app.desk.sign
    assert sign.isVisible() and "Tea" in sign.what.text and sign.what.button == "Snooze" and app.pet.pleased > 0 and not alarm.on
    for _ in range(40):
        pass_time(app, clock, 5)
    assert len(rings) == 12 and sign.isVisible()       # a minute of sound, but the sign waits for you
    app.desk.clicked(True)
    assert not sign.isVisible()
    pass_time(app, clock, 590)
    assert not sign.isVisible()
    pass_time(app, clock, 15)
    pass_time(app, clock, 1)
    assert sign.isVisible() and "Tea" in sign.what.text
    app.desk.clicked(False)
    pass_time(app, clock, 700)
    assert not sign.isVisible()


def test_it_gets_through_everything(app, clock, monkeypatch):
    app.hide_or_show()                                 # hidden with the shortcut
    app.start_focus(25, "tabby")
    ring_soon(app, clock)
    assert app.window.isVisible() and "Tea" in app.desk.sign.what.text
    app.desk.clicked(False)
    pass_time(app, clock, 1)
    assert not app.window.isVisible() and app.desk.focus.running
    app.send_home("tabby")                             # and with every pet in its box
    ring_soon(app, clock, "")
    pass_time(app, clock, 1)
    assert list(app.out) == ["tabby"] and app.desk.sign.what.text.startswith("It's")
    app.desk.clicked(False)
    pass_time(app, clock, 1)
    assert not app.out


def test_the_alarms_window(app):
    app.open_alarms()
    w = app.alarms_window
    assert w.empty.isVisible() and not w.scroll.isVisible()
    w.more.click()
    x = w.lines[0]
    assert x.alarm.on and x.alarm.due and not w.empty.isVisible()
    x.time.setTime(QTime(7, 5))
    x.text.setText("  Gym ")
    x.text.editingFinished.emit()
    x.days.setCurrentIndex(1)
    x.days.activated.emit(1)
    kept = load(app.file)["alarms"]["list"][0]
    assert (kept["at"], kept["text"], kept["days"], kept["on"]) == ("07:05", "Gym", "daily", True) and "T07:05" in kept["due"]
    x.on.click()
    w.sound.click()
    again = Easy().desk.alarms
    assert not again.list[0].on and not again.sound
    w.more.click()
    w.lines[0].gone.click()
    assert [a.text for a in app.desk.alarms.list] == [""] and len(w.lines) == 1


def test_reminders_as_often_as_you_like(app):
    app.open_settings()
    often = app.settings_window.every["water"]
    assert often.currentText() == "Every 60 min"
    often.setCurrentIndex(0)
    often.activated.emit(0)
    n = Easy().desk.nudges
    assert n.every["water"] == 15 and Nudges({"every": {"water": 1}}).every["water"] == 60
    n.switch("water", True)
    assert n.most == 4
    shown = 0
    for minute in range(120):
        n.tick(60, 0)
        if kind := n.due(minute * 60.0, "today"):
            n.show(kind, minute * 60.0)
            shown += 1
    assert shown == 8
