"""The real system calls answer sensibly, on whichever system this runs."""
from petapp.engine.world import Window
from petapp.platform import system


def test_windows_and_mouse_can_be_read(qt):
    found = system.windows()
    assert all(isinstance(w, Window) and w.box.w > 150 and w.box.h > 80 for w in found)
    assert len({w.id for w in found}) == len(found)
    assert isinstance(system.button_down(), bool) and isinstance(system.reduce_motion(), bool)


def test_quiet_signals_can_be_read(qt):
    keys = system.keys_pressed()
    assert isinstance(keys, int) and system.keys_pressed() >= keys >= 0
    assert 0 <= system.idle_seconds() < 10 ** 7
    assert isinstance(system.full_screen(), bool) and isinstance(system.front_app(), str)
