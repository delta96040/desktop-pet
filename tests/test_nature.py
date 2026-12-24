"""What the personality sliders change. No screen needed."""
import random

import pytest

from petapp.engine.brain import MOODS, Brain
from petapp.engine.nature import Nature, sentence
from petapp.features.chatter import Chatter
from petapp.pets import natures


def day(level="Calm", pointer=None, hours=8, **nature):
    """The share of time spent on each activity."""
    b = Brain(level, random.Random(4), Nature(**nature))
    b.pointer = lambda: pointer
    spent, t = {}, 0.0
    while t < hours * 3600:
        b.choose()
        spent[b.plan.act] = spent.get(b.plan.act, 0.0) + b.plan.left
        t += b.plan.left
    return {k: v / t for k, v in spent.items()}


def test_energy():
    sleepy, bouncy = day(energy=0), day(energy=100)
    assert sleepy["sleep"] > 0.6 and bouncy["sleep"] < 0.12          # "naps most of the day" has to be true
    assert bouncy["walk"] + bouncy["climb"] > 4 * (sleepy["walk"] + sleepy["climb"])


def test_curiosity_climbs_and_mischief_hops():
    assert day(curiosity=100)["climb"] > 3 * day(curiosity=0)["climb"]
    assert day(mischief=100)["happy"] > 5 * day(mischief=0).get("happy", 0)


def test_clingy_pets_come_and_shy_ones_go():
    def ways(clinginess, pointer):
        b = Brain("Calm", random.Random(1), Nature(clinginess=clinginess))
        b.pointer = lambda: pointer
        walks = []
        for _ in range(400):
            b.choose()
            walks += [b.plan.way] if b.plan.act == "walk" else []
        return sum(walks) / len(walks), len(walks)
    assert ways(100, 600)[0] > 0.9 and ways(100, -600)[0] < -0.9 and ways(100, 600)[1] > 2 * ways(50, 600)[1]
    assert ways(0, 60)[0] < -0.8 and abs(ways(0, 900)[0]) < 0.3 and abs(ways(50, 600)[0]) < 0.3


@pytest.mark.parametrize("nature", [Nature(100, 100, 100, 100, 100, 100, 100), Nature(0, 0, 0, 0, 0, 0, 0)])
def test_nature_never_breaks_the_level(nature):
    for level, mood in MOODS.items():
        b = Brain(level, random.Random(2), nature)
        b.pointer = lambda: 500
        for _ in range(300):
            b.choose()
            assert b.plan.act in mood and 0 < b.plan.left <= 210
    b = Brain("Playful", random.Random(2), nature)
    b.reduced, b.pointer = True, lambda: 500
    for _ in range(200):
        b.choose()
        assert b.plan.act in ("idle", "sit", "sleep")


def test_odd_saved_values_are_ignored():
    base = natures.nature(2)
    assert base.changed({"energy": 900, "speed": "fast", "size": True, "mischief": -4, "x": 1}) == Nature(100, 60, 20, 70, 0, 50, 50)
    assert base.changed(None) == base.changed([]) == base == base.changed(base.as_dict())


def test_the_sentence():
    assert sentence("Tabby", natures.nature(2)) == "Tabby takes short walks, follows your pointer and hardly speaks."
    assert sentence("A", Nature(0, 0, 0, 0, 100)) == "A naps most of the day, keeps to itself and never speaks. Expect trouble."


def test_every_pet_has_a_nature_and_lines():
    assert set(natures.OURS) == set(range(1, 31))
    for n in natures.OURS:
        assert len(natures.lines(n)) >= 3 and all(len(x) <= natures.LONGEST and "!" not in x for x in natures.lines(n))
        assert all(0 <= v <= 100 for v in natures.nature(n).as_dict().values())
    assert natures.tidy_lines(["  hi\n there ", "", 7, "x" * 99], 2) == ("hi there", "x" * 60)
    assert natures.tidy_lines(None, 2) == natures.lines(2) and natures.tidy_lines([], 2) == ()


def test_chatter_keeps_its_pace_and_waits_for_a_good_moment():
    def count(chattiness, may=True):
        c, n = Chatter(random.Random(3)), 0
        for _ in range(4 * 3600):
            n += c.due(1.0, {"a": (Nature(chattiness=chattiness).silence, ("x", "y"))}, may) is not None
        return n
    assert count(0) == 0 and count(100, may=False) == 0
    assert 1 <= count(5) <= 8 and 80 <= count(100) <= 160
    c = Chatter(random.Random(3))
    said = [x[1] for _ in range(9999) if (x := c.due(1.0, {"a": (120.0, ("x", "y"))}, True))]
    assert all(a != b for a, b in zip(said, said[1:]))               # never the same line twice running
