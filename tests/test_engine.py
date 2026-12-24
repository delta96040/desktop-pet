import random

import pytest

from petapp import paths
from petapp.engine.body import TOP_SPEED
from petapp.engine.brain import LEVELS, MOODS, Brain
from petapp.engine.clips import Clip, Player
from petapp.engine.pet import Pet
from petapp.engine.world import Rect, World
from petapp.pets.loader import load_pet

ONE = World([Rect(0, 25, 1000, 775)])
CLIPS = {n: Clip(0, (100, 100), 10, 0) for n in ("idle", "walk", "sit", "sleep", "happy", "held", "fall")}


def pet(world=ONE, x=500.0, y=100.0, level="Calm", seed=1) -> Pet:
    return Pet(CLIPS, world, x, y, 30, level, random.Random(seed))


def run(p: Pet, secs: float, dt=1 / 60, now=0.0) -> float:
    end = now + secs
    while now < end:
        now += dt
        p.tick(dt, now)
    return now


def test_falls_and_lands_on_the_floor():
    p = pet()
    run(p, 2)
    assert p.body.state == "ground" and p.body.y == 800


def test_a_long_pause_never_drops_it_through_the_floor():
    p = pet()
    for _ in range(40):
        p.tick(5.0, 0)
    assert p.body.y == 800


def test_thrown_the_way_it_was_flicked():
    p = pet(y=800)
    p.grab(0)
    for i in range(1, 8):
        p.drag(500 + i * 10, 800 - i * 5, i * 0.01)
    p.release(0.07)
    assert p.body.vx == pytest.approx(1000) and p.body.vy == pytest.approx(-500)
    run(p, 0.2)
    assert p.body.state == "air" and p.body.x > 700


def test_held_still_then_let_go_just_drops():
    p = pet()
    p.grab(0)
    p.drag(600, 300, 0.01)
    p.drag(600, 300, 1.0)
    p.release(1.0)
    assert (p.body.vx, p.body.vy) == (0, 0)


@pytest.mark.parametrize("vx,vy", [(9e9, 0), (-9e9, -9e9), (3000, -9000), (-50, 9e9)])
def test_no_throw_ever_loses_the_pet(vx, vy):
    p = pet()
    p.grab(0)
    p.drag(500 + vx * 0.02, 400 + vy * 0.02, 0.02)
    p.release(0.02)
    assert abs(p.body.vx) <= TOP_SPEED and abs(p.body.vy) <= TOP_SPEED
    run(p, 60)                                    # it may have caught hold of a side, and climbs down or drops later
    assert -100 <= p.body.y <= 800 and 0 <= p.body.x <= 1000


def test_walks_and_turns_at_the_edge():
    p = pet(x=940, y=799)
    run(p, 0.5)
    p.brain.do("walk", 60)
    p.brain.plan.way = 1
    seen, turned = [], False
    for i in range(400):
        p.tick(1 / 30, i / 30)
        p.brain.plan.left = 60
        seen.append(p.body.x)
        turned = turned or p.flip
    assert max(seen) == 970 and turned and min(seen) < 600


def test_walks_across_two_level_screens_but_not_off_a_higher_one():
    level = World([Rect(0, 0, 1000, 800), Rect(1000, 0, 1000, 800)])
    step = World([Rect(0, 0, 1000, 800), Rect(1000, 0, 1000, 600)])
    for world, limit in ((level, 1970), (step, 970)):
        p = pet(world, x=900, y=799)
        run(p, 0.5)
        p.brain.do("walk", 60)
        p.brain.plan.way, far = 1, 0.0
        for i in range(900):
            p.tick(1 / 30, i / 30)
            p.brain.plan.left = 60
            far = max(far, p.body.x)
        assert far == pytest.approx(limit, abs=3)


def test_unplugging_a_screen_brings_it_back():
    p = pet(World([Rect(0, 0, 1000, 800), Rect(1000, 0, 1000, 800)]), x=1500, y=799)
    run(p, 1)
    p.set_world(ONE)
    run(p, 3)
    assert p.body.state == "ground" and p.body.x <= 970 and p.body.y == 800


def test_levels_pick_only_their_own_activities():
    for level in LEVELS:
        b = Brain(level, random.Random(3))
        b.set_level(level)
        seen = set()
        for _ in range(3000):
            b.advance(5)
            seen.add(b.plan.act)
        assert seen == set(MOODS[level])


def test_resting_pet_rarely_wakes():
    p = pet(y=799)
    run(p, 2)
    p.brain.do("idle", 30)
    p.tick(0.001, 0)
    assert p.wait > 0.05


def test_missing_clips_have_a_stand_in():
    player = Player({"idle": Clip(0, (100,), 10, 0)})
    for name in ("climb", "hang", "sleep", "tap", "nonsense"):
        player.play(name)
        assert player.name == "idle"


def test_player_keeps_time():
    player = Player({"idle": Clip(5, (100, 50, 100), 10, 0)})
    player.advance(0.12)
    assert player.picture == 6
    player.advance(0.25)
    assert (player.picture, player.loops) == (6, 1)


def test_the_real_tabby_has_every_move():
    files = load_pet(paths.resources() / "pets/tabby", "builtin:tabby")
    assert set(files.clips) == {"idle", "walk", "happy", "sleep", "sit", "held", "fall", "climb", "hang", "tap"}
    assert 100 < (files.clips["idle"].ground - files.clips["idle"].top) * files.points < 120
