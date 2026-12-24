"""Copies of a pet, things you can ask it, and jumping to your keys."""
import json
import random

import pytest
from test_travel import CLIPS, FLOOR, until, world
from test_window import PERSON, Easy, app, land  # noqa: F401

from petapp import app as whole
from petapp.engine.pet import ASKS, Pet
from petapp.platform import system
from petapp.store import load


def pick(app, pet_id, text):
    next(i for i in app.own_items(pet_id) if i.text == text).action()


# copies
def test_duplicate_hops_out_beside_the_first_and_shares_its_pictures(app):
    app.pet.brain.set_level("Playful")
    pick(app, "tabby", "Duplicate")
    pick(app, "tabby#2", "Duplicate")
    assert list(app.out) == ["tabby", "tabby#2", "tabby#3"]
    twin = app.out["tabby#2"]
    assert twin.image is app.window.image and twin.isVisible() and twin.pet.brain.level == "Playful"
    assert twin.pet.body.state == "air" and twin.pet.body.vx and twin.pet.body.vy < 0
    assert app.box().is_out and app.max_out == 3 and not app.full         # copies don't use up your places


def test_copies_come_back_and_keep_the_same_settings(app):
    app.duplicate("tabby")
    app.set_nature("tabby", app.nature_of("tabby").changed({"size": 100}))
    assert app.out["tabby#2"].pet.tall == app.pet.tall
    app.save()
    again = Easy()
    again.start()
    assert set(again.out) == {"tabby", "tabby#2"} and again.out["tabby#2"].pet.tall == app.pet.tall
    again.open_nature("tabby")
    again.set_size(0)
    again.set_look("toy")
    assert again.out["tabby#2"].pet.tall == pytest.approx(again.pet.tall)


def test_sending_copies_home(app):
    for _ in range(3):
        app.duplicate("tabby")
    app.keep_only("tabby#3")
    assert list(app.out) == ["tabby#3"] and app.box().is_out
    assert "Keep only this one" not in [i.text for i in app.own_items("tabby#3")]
    app.duplicate("tabby#3")
    app.box().click()                                  # its box takes them all
    assert not app.out and not app.box().is_out
    app.box().click()
    assert list(app.out) == ["tabby"] and not [k for k in load(app.file)["pets"] if "#" in k]


def test_there_is_an_end_to_it(app):
    while app.duplicate("tabby"):
        pass
    assert len(app.out) == whole.MOST and "Duplicate" not in [i.text for i in app.own_items("tabby")]
    assert app.remarks().keys() == {"tabby"}           # a crowd isn't louder than one


def test_pets_copy_themselves_only_if_you_like(app):
    land(app)
    app.copy_themselves(9999)
    assert len(app.out) == 1
    app.open_settings()
    app.settings_window.multiply.click()
    for _ in range(50):
        for w in app.out.values():
            w.pet.body.state = "ground"
        app.copy_themselves(9999)
    assert len(app.out) == whole.CROWD and Easy().multiply


def test_a_copy_of_a_pet_that_is_gone_is_left_out(app):
    app.save()
    d = json.loads(app.file.read_text())
    d["pets"]["user:gone#2"] = {"out": True}
    app.file.write_text(json.dumps(d))
    again = Easy()
    again.start()
    assert list(again.out) == ["tabby"]


def test_a_crowd_with_no_known_place_still_lands_on_the_screen(app):
    app.save()
    d = json.loads(app.file.read_text())
    d["pets"] |= {f"tabby#{n}": {"out": True} for n in range(2, 15)}
    app.file.write_text(json.dumps(d))
    again = Easy()
    again.start()
    s = again.watcher.world.screens[0]
    assert len(again.out) == 14 and all(s.x < w.pet.body.x < s.right for w in again.out.values())


# asking
def pet(level="Calm"):
    p = Pet(CLIPS, world(), 700, 890, 26, level, random.Random(5), 110, 37, 108)
    until(p, lambda: p.body.state == "ground", 3)
    return p


@pytest.mark.parametrize("level,mood", [("Calm", ""), ("Still", ""), ("Playful", "typing"), ("Calm", "focus")])
def test_it_does_what_you_ask_whatever_else_is_going_on(level, mood):
    for name in ASKS:
        p = pet(level)
        p.set_mood(mood)
        p.ask(name)
        want = {"Walk": lambda: p.player.name == "walk", "Climb": lambda: p.body.state == "wall", "Dance": lambda: p.lift > 5,
                "Sit": lambda: p.player.name == "sit", "Sleep": lambda: p.player.name == "sleep"}[name]
        assert until(p, want, 15), (name, level, mood)
        if name == "Sit":
            until(p, lambda: False, 20)
            assert p.player.name == "sit"


def test_up_high_it_comes_down_first():
    p = pet()
    p.ask("Climb")
    assert until(p, lambda: p.body.state in ("wall", "hang") and p.body.y < 700, 30)
    p.ask("Sleep")
    assert p.body.state == "air" and until(p, lambda: p.player.name == "sleep" and p.body.y == FLOOR, 5)


# jumping
def test_jumps_are_small_and_stay_put():
    p = pet()
    p.brain.do("idle", 99)
    x, y = p.body.x, p.body.y
    p.jump()
    highest = 0
    for i in range(30):
        p.tick(1 / 60, i / 60)
        highest = max(highest, p.lift)
    assert 15 < highest <= 26 and p.lift == 0 and (p.body.x, p.body.y) == (x, y)
    p.reduce_motion(True)
    p.jump()
    assert p.lift == 0


def test_keys_make_them_jump_together_or_in_turn(app, monkeypatch):
    app.duplicate("tabby")
    keys = [10]
    monkeypatch.setattr(system, "keys_pressed", lambda: keys[0])

    def press():
        for w in app.out.values():
            w.pet.body.state, w.pet.leap = "ground", 0
        keys[0] += 1
        app.jump_to_keys()
        return [w.pet.leap > 0 for w in app.out.values()]

    assert not app.taps.isActive()                     # nothing is watched until you ask for it
    app.set_jumps("all")
    assert app.taps.isActive() and press() == [True, True]
    app.set_jumps("one")
    assert sorted((press(), press())) == [[False, True], [True, False]]
    assert Easy().jumps == "one"
    app.set_jumps("off")
    assert not app.taps.isActive()
