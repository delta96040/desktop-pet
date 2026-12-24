"""Focus, reminders, messages and the `pet` command, without a screen."""
import json
import sys

import pytest

from petapp import command
from petapp.features.focus import Focus, clock
from petapp.features.messages import Inbox, Message, result, tidy
from petapp.features.nudges import KINDS, Nudges

T = 1_800_000_000.0


# focus
def test_focus_survives_a_restart_and_sleep():
    f = Focus()
    f.start(25, "tabby", T)
    again = Focus(json.loads(json.dumps(f.as_dict())))
    assert again.running and again.pet == "tabby" and again.left(T + 600) == 900
    assert again.finished(T + 1499) == "" and again.finished(T + 1500) == "now"
    assert not again.running and again.past[-1]["whole"] is True


def test_focus_that_ended_while_closed_says_nothing():
    f = Focus()
    f.start(15, "tabby", T)
    assert Focus(f.as_dict()).finished(T + 90_000) == "long ago"


def test_stopping_early_and_a_clock_set_back():
    f = Focus()
    f.start(50, "tabby", T)
    assert f.left(T - 7200) == 3000 and f.burnt(T - 7200) == 1
    f.stop(T + 60)
    assert not f.running and f.past[-1]["whole"] is False and f.finished(T + 9999) == ""


@pytest.mark.parametrize("saved", [None, 3, {"minutes": "lots", "past": 4}, {"now": {"began": "x"}}, {"past": [1, {}]},
                                   {"now": {"began": 0, "end": 9e12, "pet": 1}}, {"now": [1]}])
def test_odd_saved_focus_is_harmless(saved):
    f = Focus(saved)
    assert f.minutes == 25 and not f.running
    f.as_dict()


def test_clock():
    assert [clock(s) for s in (1500, 1499.2, 61, 59.01, 0.4, 0)] == ["25:00", "25:00", "1:01", "1:00", "0:01", "0:00"]


# reminders
def after(n: Nudges, minutes: float, idle: float = 0.0) -> None:
    for _ in range(int(minutes * 6)):
        n.tick(10, idle)


def test_reminders_start_off_and_count_only_active_time():
    n = Nudges()
    after(n, 500)
    assert n.due(T, "d") == ""
    n.switch("stretch", True)
    after(n, 49)
    after(n, 200, idle=100)
    assert n.due(T, "d") == ""
    after(n, 2)
    assert n.due(T, "d") == "stretch"


def test_a_real_break_starts_the_count_again_except_for_water():
    n = Nudges({"on": ["stretch", "water"]})
    after(n, 45)
    n.tick(10, 301)
    after(n, 16)
    assert n.due(T, "d") == "water"


def test_never_more_than_two_an_hour():
    n = Nudges({"on": list(KINDS)})
    for i in range(2):
        after(n, 61)
        assert n.show(n.due(T + i, "d"), T + i)
    after(n, 61)
    assert n.due(T + 5, "d") == "" and n.due(T + 3700, "d")


def test_not_today_and_ignored_twice_last_until_tomorrow():
    n = Nudges({"on": ["eyes"]})
    after(n, 31)
    n.answered(False, "mon")
    n.due(T, "mon")
    assert n.due(T, "mon") == "eyes"
    n = Nudges({"on": ["eyes"]})
    after(n, 31)
    n.due(T, "mon")
    n.answered(False, "mon")
    n.answered(False, "mon")
    assert n.due(T, "mon") == "" and Nudges(n.as_dict()).quiet_day == "mon" and n.due(T, "tue") == "eyes"
    n.not_today("tue")
    assert n.due(T, "tue") == ""


# messages
def test_messages_become_one_short_plain_line():
    assert tidy("  a\n\tb\x00\x1b[31m ") == "a b [31m"
    assert len(tidy("x" * 500)) == 80 and tidy(None) == "None"


def test_several_results_become_one_visit():
    box = Inbox()
    box.add(Message("say", "hi"))
    for ok in (True, True, False):
        box.add(result(ok, "x"))
    first = box.next()
    assert (first.text, first.mark) == ("2 finished, 1 failed", "cross")
    assert box.next().text == "hi" and box.next() is None
    box.add(result(True, "a"))
    box.add(result(True, "b"))
    assert box.next().text == "2 finished"
    box.add(result(True, "make finished in 3 seconds"))
    assert box.next().text == "make finished in 3 seconds"


# the command
def test_titles_never_show_secrets():
    assert command.title(["/usr/bin/make", "build"]) == "make build"
    assert command.title(["C:\\x\\npm.cmd", "test"]) == "npm.cmd test"
    assert command.title(["curl", "-H", "Authorization: abc"]) == "curl"
    assert command.title(["mysql", "user:pa$$word@host"]) == "mysql"


def test_lengths_read_naturally():
    assert [command.length(s) for s in (0.1, 1, 41, 89, 95, 600)] == \
        ["1 second", "1 second", "41 seconds", "89 seconds", "2 minutes", "10 minutes"]


@pytest.mark.parametrize("code", [0, 3])
def test_run_passes_the_result_on(monkeypatch, code):
    sent = []
    monkeypatch.setattr(command, "send", lambda m: sent.append(m) or True)
    assert command.main(["run", "--", sys.executable, "-c", f"raise SystemExit({code})"]) == code
    assert sent[0]["ok"] is (code == 0) and ("finished in" if code == 0 else "failed after") in sent[0]["text"]


def test_run_still_works_when_the_app_is_closed(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("PETAPP_DATA", str(tmp_path))
    assert command.main(["run", sys.executable, "-c", "pass"]) == 0
    assert "isn't open" in capsys.readouterr().err
    assert command.main(["say", "hello"]) == 1
    assert command.main(["run", "--", "no-such-program-here"]) == 127
    assert command.main([]) == 2 and command.main(["run", "--"]) == 2 and command.main(["--help"]) == 0
