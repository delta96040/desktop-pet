"""When pets hide, settle and greet."""
import pytest

from petapp.engine.quiet import AWAY_AFTER, Quiet, Rules, Signals


class Day:
    """A person at a computer, half a second at a time."""

    def __init__(self, **rules) -> None:
        self.q, self.now, self.keys = Quiet(Rules(**rules)), 0.0, 100
        self.look()

    def look(self, **s):
        return self.q.judge(Signals(self.keys, **{"idle": 0.0, **s}), self.now)

    def type(self, secs: float, every: float = 0.5):
        end, v = self.now + secs, None
        while self.now < end:
            self.now += every
            self.keys += 1
            v = self.look()
        return v

    def rest(self, secs: float):
        self.now += secs
        return self.look()


def test_opening_the_app_is_not_typing():
    assert Day().look().mood == ""


def test_taps_then_settles_after_two_minutes_then_returns_to_normal():
    d = Day()
    assert d.type(100).mood == "typing"
    assert d.type(25).mood == "settled"
    assert d.rest(5).mood == "settled"
    assert d.rest(6).mood == ""
    assert d.type(1).mood == "typing"          # a new stretch starts from the beginning


def test_a_short_pause_does_not_start_the_two_minutes_again():
    d = Day()
    d.type(70)
    assert d.rest(8).mood == "listening"
    assert d.type(60).mood == "settled"


def test_rules_can_be_switched_off():
    assert Day(on=False).type(200).mood == "" and Day(typing=False).type(200).mood == ""
    assert Day(on=False).look(full_screen=True).hidden == ""
    assert Day(full_screen=False).look(full_screen=True).hidden == ""
    assert Day(on=False, apps=["zoom"]).look(front_app="zoom").hidden == ""
    assert Day(apps=["zoom"]).look(front_app="zoom").hidden == "app"


def test_the_shortcut_works_whatever_the_rules():
    d = Day(on=False)
    d.q.asked = True
    assert d.look().hidden == "asked"


def test_greets_once_after_ten_minutes_away():
    d = Day(on=False)
    assert d.look(idle=AWAY_AFTER - 1).mood == ""
    assert not d.look(idle=1).greet
    assert d.look(idle=AWAY_AFTER + 1).mood == "away"
    back = d.look(idle=0.2)
    assert back.greet and back.mood == "" and not d.look(idle=0.2).greet


@pytest.mark.parametrize("saved", [None, 7, [], {"on": "maybe", "apps": 3}, {"apps": [1, None]}])
def test_odd_saved_rules_are_harmless(saved):
    r = Rules.read(saved, ["usual"])
    assert r.on and all(isinstance(a, str) for a in r.apps)
    assert Rules.read(r.as_dict(), []) == r
