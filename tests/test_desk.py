"""Signs, focus and messages on the real windows, without a real screen."""
import subprocess
import sys
import time
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from petapp import store
from petapp.features.messages import Message, result
from test_window import DESKTOP, PERSON, app, land  # noqa: F401
from petapp.engine.world import Rect, Window


@pytest.fixture
def clock(monkeypatch):
    """A clock the test can move."""
    now = [time.time()]
    monkeypatch.setattr(time, "time", lambda: now[0])
    return now


def pass_time(a, clock, secs):
    clock[0] += secs
    a.ticked -= min(secs, 5)
    a.look_around()


def test_focus_from_start_to_break(app, clock):
    app.start_focus(25, "tabby")
    sign = app.desk.sign
    assert sign.isVisible() and sign.what.text == "25:00" and app.pet.player.name == "sit"
    assert app.tray.focus_line.text() == "Stop focus" and app.focus_items()[0].text == "Stop focus"
    app.desk.heard({"do": "done", "ok": True, "text": "make finished"})
    pass_time(app, clock, 750)
    assert sign.what.text == "12:30" and sign.what.match == pytest.approx(0.5)     # the message waits
    pass_time(app, clock, 751)
    assert sign.what.text == "Break time. Five minutes." and app.pet.mood == "break" and app.pet.pleased > 0
    app.desk.clicked(False)
    pass_time(app, clock, 1)
    assert sign.what.text == "make finished"
    pass_time(app, clock, 301)
    assert app.pet.mood == ""


def test_stopping_focus_has_no_fuss(app, clock):
    app.start_focus(15)
    app.stop_focus()
    assert not app.desk.sign.isVisible() and app.pet.mood == "" and not app.desk.focus.running
    assert store.load(app.file)["focus"]["minutes"] == 15


def test_focus_goes_on_when_the_app_restarts(app, clock):
    app.start_focus(50, "tabby")
    again = type(app)()
    again.start()
    again.look_around()
    assert again.desk.focus.running and again.desk.sign.isVisible()
    again.link.close()


def test_the_break_is_shown_over_a_full_screen_app_but_results_wait(app, clock):
    app.start_focus(15, "tabby")
    PERSON["full"] = True
    pass_time(app, clock, 10)
    assert not app.window.isVisible() and not app.desk.sign.isVisible()
    pass_time(app, clock, 900)
    pass_time(app, clock, 1)
    assert app.window.isVisible() and app.desk.sign.what.text.startswith("Break")
    app.desk.clicked(False)
    app.desk.inbox.add(result(True, "make finished"))
    pass_time(app, clock, 1)
    assert not app.window.isVisible() and not app.desk.sign.isVisible()
    PERSON["full"] = False
    pass_time(app, clock, 1)
    assert app.desk.sign.isVisible() and app.desk.sign.what.mark == "tick"


def test_signs_go_away_by_themselves_only_while_you_are_there(app, clock):
    app.desk.inbox.add(Message("say", "Tea", secs=20))
    pass_time(app, clock, 1)
    PERSON["idle"] = 100
    for _ in range(20):
        pass_time(app, clock, 5)
    assert app.desk.sign.isVisible()
    PERSON["idle"] = 0
    for _ in range(5):
        pass_time(app, clock, 5)
    assert not app.desk.sign.isVisible()


def test_reminder_waits_for_a_pause_and_not_today_works(app, clock):
    app.switch_nudge("stretch", True)
    app.desk.nudges.active["stretch"] = 3001
    pass_time(app, clock, 1)
    assert not app.desk.sign.isVisible()          # hands still busy
    PERSON["idle"] = 3
    pass_time(app, clock, 1)
    sign = app.desk.sign
    assert sign.isVisible() and sign.what.button == "Not today"
    QTest.mouseClick(sign, Qt.MouseButton.LeftButton, pos=QPoint(sign.width() - 24, 18))
    assert not sign.isVisible() and app.desk.nudges.quiet_day


def test_the_sign_follows_the_pet_and_stays_on_the_screen(app, clock):
    app.desk.inbox.add(Message("say", "A fairly long message from somewhere", secs=20))
    pass_time(app, clock, 1)
    sign, s = app.desk.sign, app.pet.world.screens[0]
    for x in (30, s.w / 2, s.right - 30):
        app.pet.body.x = x
        app.window.wake()
        assert s.x <= sign.x() and sign.x() + sign.width() <= s.right
        assert sign.y() + sign.height() < app.window.head() + 1 and 0 < sign.tail < sign.width()
    app.pet.body.y = s.y + 95                      # no room above: beside it
    app.desk.follow()
    assert sign.y() >= s.y and not sign.geometry().contains(QPoint(int(app.pet.body.x), int(app.pet.body.y - 50)))


def test_sending_the_pet_home_takes_its_sign_along(app, clock):
    app.toggle("shiba")
    app.start_focus(25, "tabby")
    app.send_home("tabby")
    pass_time(app, clock, 1)
    assert app.desk.holder is app.out["shiba"] and app.desk.sign.isVisible()
    app.send_home("shiba")
    pass_time(app, clock, 1)
    assert not app.desk.sign.isVisible() and app.desk.focus.running


def test_the_focus_window(app, clock):
    app.open_focus()
    w = app.focus_window
    assert w.clock.text() == "25:00" and w.go.text() == "Start" and "Tabby will sit" in w.say.text()
    w.lengths.button(50).click()
    assert w.clock.text() == "50:00" and app.focus_items()[0].text == "Start 50 min focus"
    app.tray.menu.aboutToShow.emit()
    assert app.tray.focus_line.text() == "Start 50 min focus"
    w.go.click()
    assert app.desk.focus.running and w.go.text() == "Stop" and not w.lengths.button(15).isEnabled()
    pass_time(app, clock, 3001)
    assert w.go.text() == "Start" and w.say.text() == "Done. That was 50 minutes. Take a break."
    w.go.click()
    w.go.click()
    assert w.say.text().startswith("Stopped")
    QTest.keyClick(w, Qt.Key.Key_Escape)


def test_the_pet_command_reaches_the_app(app, clock):
    """A separate program, as in real life."""
    env_src = str(Path(__file__).resolve().parent.parent / "src")
    def call(*args):
        import os
        p = subprocess.Popen([sys.executable, "-m", "petapp.command", *args], env={**os.environ, "PYTHONPATH": env_src}, stderr=subprocess.PIPE)
        end = time.monotonic() + 10
        while p.poll() is None and time.monotonic() < end:
            QApplication.processEvents()
            time.sleep(0.01)
        return p.returncode
    assert call("say", "Tea is <b>ready</b>") == 0
    assert app.desk.inbox.waiting[-1].text == "Tea is <b>ready</b>"
    assert call("run", "--", sys.executable, "-c", "raise SystemExit(4)") == 4
    assert app.desk.inbox.waiting[-1].mark == "cross"


def test_rubbish_sent_to_the_app_is_ignored(app):
    for m in ({}, {"do": 3}, {"do": "say"}, {"do": "done", "text": ["x"]}, {"do": "done", "ok": "yes", "text": "t"}):
        app.desk.heard(m)
    assert all(isinstance(m.text, str) for m in app.desk.inbox.waiting)
    assert app.desk.inbox.waiting[-1].mark == "cross"
