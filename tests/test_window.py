"""Clicks and drags on the real window class, without a real screen."""
import random

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from petapp import app as app_module
from petapp import store
from petapp.platform import system
from petapp.ui import pet_window


@pytest.fixture
def app(monkeypatch, tmp_path):
    qt = QApplication.instance() or QApplication([])
    qt.setQuitOnLastWindowClosed(False)
    monkeypatch.setenv("PETAPP_DATA", str(tmp_path))
    for name in ("start", "float_on_top", "pass_clicks"):
        monkeypatch.setattr(system, name, lambda *a: None)
    monkeypatch.setattr(system, "reduce_motion", lambda: False)
    a = app_module.App()
    a.pet.brain.rng = random.Random(1)
    a.start()
    land(a)
    yield a
    a.window.vanish()


def land(a):
    for i in range(240):
        a.pet.tick(1 / 60, i / 60)
    assert a.pet.body.state == "ground"
    a.pet.brain.do("idle", 60)
    a.window.wake()


def middle(a) -> QPoint:
    return QPoint(a.window.width() // 2, int(a.window.feet().y()) - 30)


def test_pet_is_solid_and_the_corner_is_not(app):
    assert app.window.solid(middle(app))
    assert not app.window.solid(QPoint(2, 2))
    assert not app.window.solid(QPoint(app.window.width() - 40, 40))


def test_feet_touch_the_floor(app):
    floor = app.pet.world.screens[0].bottom
    img = app.window.grab().toImage()
    k = img.width() / app.window.width()
    low = max(y for y in range(img.height()) if any(img.pixelColor(x, y).alpha() > 120 for x in range(0, img.width(), 2)))
    assert floor - 1 <= app.window.y() + (low + 1) / k <= floor + 2.5


def test_click_makes_it_happy(app):
    QTest.mouseClick(app.window, Qt.MouseButton.LeftButton, pos=middle(app))
    assert app.pet.player.name == "happy" and app.pet.body.state == "ground"


def test_drag_picks_it_up_and_let_go_drops_it(app):
    at, x = middle(app), app.pet.body.x
    QTest.mousePress(app.window, Qt.MouseButton.LeftButton, pos=at)
    QTest.mouseMove(app.window, at + QPoint(1, 1))
    assert app.pet.body.state == "ground"
    QTest.mouseMove(app.window, at + QPoint(-60, -200))
    assert app.pet.body.state == "held" and app.pet.player.name == "held" and app.pet.body.x < x
    QTest.mouseRelease(app.window, Qt.MouseButton.LeftButton, pos=at)
    assert app.pet.body.state == "air" and app.window.press is None


def test_menu_changes_level_and_sends_home(app, monkeypatch):
    shown = []
    monkeypatch.setattr(pet_window, "show_menu", lambda _w, items, _at: shown.append(items))
    from PySide6.QtGui import QContextMenuEvent
    ask = lambda: app.window.contextMenuEvent(QContextMenuEvent(QContextMenuEvent.Reason.Mouse, middle(app), QPoint(5, 5)))
    ask()
    assert [i.text for i in shown[0]] == ["How lively", "Still", "Calm", "Playful", "", "Send home"]
    assert [i.text for i in shown[0] if i.ticked] == ["Calm"]
    shown[0][3].action()
    ask()
    assert [i.text for i in shown[1] if i.ticked] == ["Playful"]
    assert store.load(app.file)["level"] == "Playful"
    shown[1][-1].action()
    assert not app.window.isVisible() and app.tray.out.text() == "Bring Tabby out"
    app.tray.out.trigger()
    assert app.window.isVisible() and app.tray.out.text() == "Send Tabby home"


def test_position_is_remembered(app):
    app.pet.body.x = 333
    app.save()
    again = app_module.App()
    assert abs(again.pet.body.x - 333) < 1
    again.file.write_text('{"version":1,"x":99999,"y":-50000}')
    assert app_module.App().pet.body.x < 99999
