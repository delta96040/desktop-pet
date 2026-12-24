"""Windows as terrain: which edges count, and getting about on them."""
import math
import random

import pytest

from petapp.engine.clips import Clip
from petapp.engine.pet import Pet
from petapp.engine.travel import Hop
from petapp.engine.world import Ledge, Rect, Window, World

SCREEN = Rect(0, 25, 1400, 875)
FLOOR = 900
NAMES = ("idle", "walk", "sit", "sleep", "happy", "held", "fall", "climb", "hang")
CLIPS = {n: Clip(0, (100, 100), 10, 0) for n in NAMES}


def world(*boxes, screens=(SCREEN,)) -> World:
    return World(list(screens), [Window(i + 1, Rect(*b)) for i, b in enumerate(boxes)])


def pet(w, x=500.0, y=None, act="idle", way=1, level="Calm", seed=1) -> Pet:
    p = Pet(CLIPS, w, x, (y or FLOOR) - 1, 26, level, random.Random(seed), tall=110, reach=37, hang_length=108)
    for i in range(30):
        p.tick(1 / 60, i / 60)
    assert p.body.state == "ground"
    p.brain.do(act, 60)
    p.brain.plan.way = way
    return p


def until(p, test, secs=40.0, keep=True) -> bool:
    for i in range(int(secs * 60)):
        p.tick(1 / 60, i / 60)
        if keep:
            p.brain.plan.left = max(p.brain.plan.left, 5)
        if test():
            return True
    return False


def tops(w, win) -> list[tuple[float, float]]:
    return sorted((e.x0, e.x1) for e in w.ledges if e.win == win)


# what can be seen
def test_a_window_gives_a_top_and_two_sides():
    w = world((300, 400, 500, 300))
    assert tops(w, 1) == [(300, 800)] and {(s.x, s.side) for s in w.walls} == {(300, -1), (800, 1)}


def test_covered_parts_do_not_count():
    w = world((500, 300, 200, 300), (300, 400, 600, 300))
    assert tops(w, 2) == [(300, 500), (700, 900)]
    assert tops(world((250, 300, 700, 500), (300, 400, 600, 300)), 2) == []
    assert not [s for s in world((250, 300, 700, 500), (300, 400, 600, 300)).walls if s.win == 2]


def test_no_standing_where_the_pet_would_be_cut_off():
    assert tops(world((0, 25, 1400, 875)), 1) == []           # fills the screen
    assert tops(world((100, 60, 500, 500)), 1) == []          # too close to the top
    assert tops(world((-300, 400, 500, 300)), 1) == [(0, 200)]
    assert {s.side for s in world((-300, 400, 500, 300)).walls} == {1}
    assert tops(world((3000, 400, 500, 300)), 1) == []


def test_two_screens_of_different_heights():
    screens = (SCREEN, Rect(1400, 200, 1000, 500))
    w = world((1200, 400, 600, 200), screens=screens)
    assert w.walkable(1300, next(e for e in w.ledges if e.win == 1)) == (1200, 1800)
    assert tops(world((1300, 230, 600, 200), screens=screens), 1) == [(1300, 1400)]


# getting about
def test_lands_on_a_window():
    p = pet(world((300, 400, 500, 300)), y=400)
    assert (p.body.y, p.body.host) == (400, 1)


def test_climbs_up_and_stands_on_top():
    p = pet(world((800, 500, 400, 300)), act="climb")
    states = set()
    assert until(p, lambda: states.add(p.body.state) or p.body.host == 1 and p.body.state == "ground")
    assert {"wall", "hop"} <= states and p.body.y == 500 and 826 <= p.body.x <= 1174


def test_a_window_far_above_the_floor_is_out_of_reach():
    p = pet(world((800, 300, 400, 300)), act="climb")
    p.tick(1 / 60, 0)
    assert p.target.win < 0                       # so it takes the side of the screen


def test_climbs_the_right_side_facing_left():
    p = pet(world((100, 500, 300, 390)), x=700, act="climb")
    assert until(p, lambda: p.body.state == "wall")
    assert p.flip and p.body.x == pytest.approx(400 + 35)


def test_does_not_climb_a_corner_it_cannot_see():
    w = world((700, 400, 200, 300), (1100, 400, 200, 300), (800, 500, 400, 390))
    p = pet(w, act="climb")
    p.tick(1 / 60, 0)
    assert p.target is None or p.target.win != 3


@pytest.mark.parametrize("boxes", [(), ((0, 25, 1400, 875),)], ids=["empty desktop", "one app fills the screen"])
@pytest.mark.parametrize("ending", ["hang", "leap", "down"])
@pytest.mark.parametrize("x, side", [(300.0, 1), (1100.0, -1)])
def test_climbs_the_side_of_the_screen(boxes, ending, x, side, monkeypatch):
    monkeypatch.setattr("petapp.engine.travel.ENDINGS", (ending,))
    p, seen, high = pet(world(*boxes), x=x, act="climb"), [], [FLOOR]

    def look():
        high[0] = min(high[0], p.body.y)
        if p.body.state not in seen[-1:]:
            seen.append(p.body.state)
        assert 0 <= p.body.x <= 1400 and p.body.y - 110 >= 25 - 6    # never cut off at the top
        if p.body.state == "wall":
            assert p.body.x == pytest.approx(35 if side > 0 else 1365) and p.flip == (side > 0)
        return len(seen) > 2 and p.body.state == "ground"
    assert until(p, look, 60)
    assert seen == {"hang": ["ground", "wall", "hop", "hang", "air", "ground"], "leap": ["ground", "wall", "air", "ground"],
                    "down": ["ground", "wall", "ground"]}[ending]
    assert high[0] < FLOOR - 200 and p.body.host is None


def test_no_climbing_between_two_screens_that_touch():
    w = world(screens=(SCREEN, Rect(1400, 25, 1000, 600)))
    assert {(s.x, s.y0, s.y1, s.side) for s in w.sides} == {(0, 25, 900, 1), (1400, 625, 900, -1), (2400, 25, 625, -1)}


def test_lets_go_when_the_screen_changes():
    p = pet(world(), act="climb")
    assert until(p, lambda: p.body.state == "wall" and p.body.y < 700)
    p.set_world(world((300, 500, 400, 300)))
    assert p.body.state == "wall"                 # a window opening makes no difference
    p.set_world(world(screens=(Rect(0, 25, 1200, 800),)))
    assert p.body.state == "air"


@pytest.mark.parametrize("level", ["Calm", "Playful"])
def test_climbs_often_even_when_one_app_fills_the_screen(level):
    p, now, climbs, was = pet(world((0, 25, 1400, 875)), level=level), 0.0, 0, ""
    p.brain.plan.left = 0
    while now < 3600:
        dt = min(p.wait, 0.25)
        now += dt
        p.tick(dt, now)
        climbs += p.body.state == "wall" != was
        was = p.body.state
    assert climbs >= 20


def test_shows_off_when_brought_out():
    p, seen = pet(world((0, 25, 1400, 875))), []
    p.brain.show_off()
    p.brain.plan.left = 0

    def look():
        if p.player.name not in seen:
            seen.append(p.player.name)
        return {"happy", "climb", "hang", "fall", "sit", "walk"} <= set(seen)
    assert until(p, look, 75, keep=False), seen
    p = pet(world(), level="Still")               # never more than its level allows
    p.brain.show_off()
    for _ in range(20):
        p.brain.choose()
        assert p.brain.plan.act in ("sit", "sleep")


def test_hangs_from_the_bottom_then_drops():
    p = pet(world((300, 300, 500, 200)), y=300, act="walk")
    p.side, p.way, p.body.state, p.body.x, p.body.y = 1, 1, "wall", 835, 360
    assert until(p, lambda: p.body.state == "hang")
    assert p.body.y - 108 == pytest.approx(500, abs=3) and p.player.name == "hang"
    assert until(p, lambda: p.body.state == "ground" and p.body.y == FLOOR, 12)


def test_climbs_down_to_the_floor_when_the_window_reaches_it():
    p = pet(world((300, 300, 500, 590)), y=300, act="walk")
    p.side, p.way, p.body.state, p.body.x, p.body.y = -1, 1, "wall", 265, 360
    assert until(p, lambda: p.body.state == "ground")
    assert p.body.y == FLOOR and p.body.host is None


def test_gets_off_a_window_both_ways_and_sometimes_turns():
    seen = set()
    for seed in range(40):
        p = pet(world((300, 300, 500, 300)), x=700, y=300, act="walk", seed=seed)
        until(p, lambda: p.body.state != "ground" or p.flip, 5)
        seen.add(p.body.state)
    assert seen == {"ground", "hop", "air"}


# windows that move
@pytest.mark.parametrize("state", ["ground", "wall", "hang", "hop"])
def test_rides_along(state):
    a, b = world((300, 300, 500, 200)), world((360, 330, 500, 200))
    p = pet(a, y=300)
    at = {"ground": (500, 300), "wall": (835, 400), "hang": (400, 606), "hop": (835, 400)}[state]
    p.body.state, p.side, p.way, (p.body.x, p.body.y), p.left = state, 1, -1, at, 9
    if state == "hop":
        p.hop = Hop(at, (774, 300), "stand")
    p.set_world(b)
    assert (p.body.x, p.body.y) == (at[0] + 60, at[1] + 30) and p.body.state == state
    if state == "hop":
        assert until(p, lambda: p.body.state == "ground", 1) and p.body.y == 330


@pytest.mark.parametrize("state", ["ground", "wall", "hang", "hop"])
def test_falls_when_the_window_closes(state):
    p = pet(world((300, 300, 500, 200)), y=300)
    p.body.state, p.side, p.left = state, 1, 9
    p.hop = Hop((1, 1), (2, 2), "stand") if state == "hop" else None
    p.set_world(world())
    assert p.body.state == "air" and p.body.host is None and p.hop is None
    assert until(p, lambda: p.body.state == "ground") and p.body.y == FLOOR


def test_falls_when_another_window_covers_it():
    p = pet(world((300, 300, 500, 200)), y=300)
    covered = World([SCREEN], [Window(9, Rect(200, 200, 900, 500)), Window(1, Rect(300, 300, 500, 200))])
    p.set_world(covered)
    assert p.body.state == "air"


def test_resizing_leaves_it_where_it_stands_but_never_over_the_edge():
    p = pet(world((300, 300, 500, 200)), x=700, y=300)
    p.set_world(world((200, 300, 600, 200)))
    assert p.body.x == 700
    p.set_world(world((200, 300, 300, 200)))
    assert p.body.x == 474 and p.body.state == "ground"


def test_reduce_motion_means_no_wandering():
    p = pet(world((300, 500, 500, 390)), level="Playful")
    p.reduce_motion(True)
    seen = set()
    for _ in range(500):
        p.brain.choose()
        seen.add(p.brain.plan.act)
    assert seen <= {"idle", "sit", "sleep"}


def test_a_long_busy_day_never_loses_a_pet():
    """Four hours in which windows keep moving, opening and closing."""
    rng = random.Random(5)
    boxes = {}
    p, now, seen = pet(world(), level="Playful"), 0.0, set()
    for step in range(60_000):
        if rng.random() < 0.02:
            i = rng.randrange(1, 6)
            if i in boxes and rng.random() < 0.3:
                del boxes[i]
            else:
                boxes[i] = Rect(rng.uniform(-300, 1300), rng.uniform(0, 850), rng.uniform(160, 1400), rng.uniform(90, 875))
            p.set_world(World([SCREEN], [Window(k, v) for k, v in boxes.items()]))
        if rng.random() < 0.001:
            p.grab(now)
            p.drag(rng.uniform(-50, 1500), rng.uniform(-50, 950), now + 0.01)
            p.release(now + 0.02)
        dt = min(p.wait, 0.25)
        now += dt
        p.tick(dt, now)
        b = p.body
        seen.add(b.state)
        assert math.isfinite(b.x) and math.isfinite(b.y)
        if b.state in ("ground", "hang"):
            assert 0 <= b.x <= 1400 and 25 <= b.y <= FLOOR + 1, (step, b.state, b.x, b.y)
    assert seen >= {"ground", "air", "wall", "hop", "hang"}, seen


def test_ledges_side_by_side_are_one_path():
    w = world((100, 400, 400, 300), (500, 400, 400, 300))
    assert w.walkable(200, Ledge(100, 500, 400, 1)) == (100, 900)
    p = pet(w, x=450, y=400, act="walk")
    assert until(p, lambda: p.body.host == 2, 5)


# put somewhere by a person
def put(p, x, y, vx=0.0, vy=0.0):
    p.grab(0)
    p.drag(x - vx * 0.05, y - vy * 0.05, 1.0)
    p.drag(x, y, 1.05)
    p.release(1.05)


@pytest.mark.parametrize("x,side", [(10, 1), (26, 1), (60, 1), (1390, -1)])
def test_let_go_at_the_side_of_the_screen_it_holds_on_and_climbs(x, side):
    p = pet(world())
    put(p, x, 600)
    assert until(p, lambda: p.body.state == "wall", 0.5) and p.side == side and p.body.y == pytest.approx(600, abs=3)
    assert until(p, lambda: p.body.state == "hang", 20) and p.body.y < 150
    assert until(p, lambda: p.body.state == "ground", 20)


@pytest.mark.parametrize("y", [20, 100, 150])
def test_let_go_at_the_top_it_hangs(y):
    p = pet(world())
    put(p, 700, y)
    assert until(p, lambda: p.body.state == "hang", 0.5) and p.body.x == 700
    assert until(p, lambda: p.body.state == "ground", 20)


def test_let_go_beside_a_window_it_climbs_onto_it():
    p = pet(world((500, 400, 500, 300)))
    put(p, 470, 600)
    assert until(p, lambda: p.body.state == "wall", 0.5) and p.body.host == 1
    assert until(p, lambda: p.body.state == "ground", 10) and (p.body.host, p.body.y) == (1, 400)


def test_let_go_in_the_middle_it_drops_then_goes_climbing():
    for level in ("Calm", "Playful"):
        p = pet(world(), level=level)
        put(p, 700, 500)
        assert p.body.state == "air" and until(p, lambda: p.body.state == "ground", 3, keep=False)
        assert until(p, lambda: p.body.state == "wall", 16, keep=False), level
        assert until(p, lambda: p.body.state == "hang", 25, keep=False), level


def test_thrown_at_the_side_it_catches_on():
    p = pet(world())
    put(p, 1100, 500, vx=1800)
    assert until(p, lambda: p.body.state == "wall", 1.5) and p.side == -1
    p = pet(world())
    put(p, 40, 500, vx=1800)                      # away from the side is a throw, not a grip
    assert p.body.state == "air"


def test_with_reduce_motion_it_only_drops():
    p = pet(world())
    p.reduce_motion(True)
    put(p, 26, 600)
    assert p.body.state == "air" and until(p, lambda: p.body.state == "ground", 3)


def test_the_top_of_a_lower_screen_is_no_place_to_hang():
    p = pet(world(screens=(SCREEN, Rect(0, 900, 1400, 800))))
    put(p, 700, 985)
    assert p.body.state == "air"


def test_a_row_of_widgets_is_one_path():
    w = world((16, 409, 344, 344), (376, 409, 344, 344))
    assert w.walkable(200, next(e for e in w.ledges if e.win == 1)) == (16, 720)
    covered = world((300, 300, 200, 300), (16, 409, 344, 344), (376, 409, 344, 344))
    assert covered.walkable(200, next(e for e in covered.ledges if e.win == 2)) == (16, 300)
    p = pet(w, x=560, y=409, act="walk", way=-1, level="Still")
    assert until(p, lambda: p.body.x < 200) and p.body.y == 409 and p.body.host == 1


@pytest.mark.parametrize("by", [0.35, 0.5, 2.0, 2.5])
def test_pets_of_every_size_get_about(by):
    w = world((16, 409, 344, 344), (376, 409, 344, 344), (900, 300, 400, 400))
    p = Pet(CLIPS, w, 700, 890, 26 * by, "Playful", random.Random(3), 110 * by, 37 * by, 108 * by)
    seen = set()
    for i in range(20 * 60 * 25):                 # twenty minutes
        p.tick(0.04, i * 0.04)
        seen.add(p.body.state)
        assert -20 <= p.body.x <= 1420 and p.body.y <= FLOOR + 1
    assert {"ground", "wall", "hang", "air"} <= seen
    for x, y, state in ((20, 600, "wall"), (700, 60, "hang")):
        put(p, x, y)
        assert until(p, lambda: p.body.state == state, 0.6), (x, y)
