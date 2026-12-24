"""Clicks and drags on the real window class, without a real screen."""
import random

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from petapp import app as app_module
from petapp import store
from petapp.engine.world import Rect, Window
from petapp.platform import system
from petapp.ui import pet_window


@pytest.fixture
def app(monkeypatch, tmp_path):
    qt = QApplication.instance() or QApplication([])
    qt.setQuitOnLastWindowClosed(False)
    monkeypatch.setenv("PETAPP_DATA", str(tmp_path))
    for name in ("start", "come_forward", "float_on_top", "pass_clicks"):
        monkeypatch.setattr(system, name, lambda *a: None)
    monkeypatch.setattr(system, "reduce_motion", lambda: False)
    monkeypatch.setattr(system, "windows", lambda: list(DESKTOP))
    monkeypatch.setattr(system, "button_down", lambda: False)
    PERSON.update(keys=0, idle=0.0, full=False, app="")
    for name, key in (("keys_pressed", "keys"), ("idle_seconds", "idle"), ("full_screen", "full"), ("front_app", "app")):
        monkeypatch.setattr(system, name, lambda key=key: PERSON[key])
    monkeypatch.setattr(system, "hide_hotkey", lambda pressed, keys: True)
    monkeypatch.setattr(system, "play", lambda sound: PLAYED.append(sound.stem))
    DESKTOP.clear()
    (tmp_path / "settings.json").write_text('{"version": 2, "pets": {"tabby": {"out": true}}}')
    a = Easy()
    a.start()
    a.pet.brain.rng = random.Random(1)
    land(a)
    yield a
    for pet_id in list(a.out):
        a.send_home(pet_id)
    a.link.close()
    a.desk.hide()
    for w in (a.pets_window, a.add_window, a.focus_window, a.settings_window, a.nature_window, a.welcome_window,
              a.community_window, a.more_window):
        if w:
            w.close()
            w.deleteLater()


class Easy(app_module.App):
    """The app, with short names for the tabby."""
    window = property(lambda self: self.out["tabby"])
    pet = property(lambda self: self.window.pet)

    def box(self, pet_id="tabby"):
        if not self.pets_window:
            self.open_pets()
        return self.pets_window.boxes[pet_id]


DESKTOP: list[Window] = []
PLAYED: list[str] = []
PERSON: dict = {}          # what the person at the computer is doing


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
    assert [i.text for i in shown[0]] == ["Start 25 min focus", "Ask it to", "How lively", "Still", "Calm", "Playful", "", "Duplicate", "Change pet", "Tabby's settings", "Send home"]
    assert [i.text for i in shown[0] if i.ticked] == ["Calm"]
    shown[0][5].action()
    ask()
    assert [i.text for i in shown[1] if i.ticked] == ["Playful"]
    assert store.load(app.file)["pets"]["tabby"]["level"] == "Playful"
    shown[1][-1].action()
    assert not app.out and not app.box().is_out
    app.box().click()
    assert app.window.isVisible() and app.box().is_out
    assert app.pet.brain.level == "Playful"


def test_position_is_remembered(app):
    app.pet.body.x = 333
    app.save()
    again = Easy()
    again.bring_out("tabby")
    assert abs(again.pet.body.x - 333) < 1


@pytest.mark.parametrize("text", [
    '{"version":2,"pets":{"tabby":{"x":99999,"y":-50000,"out":true,"level":"Loud"}},"max_out":"lots"}',
    '{"version":2,"pets":[1,2]}', '{"version":2,"pets":{"tabby":7,"gone":{"out":true}}}', '[]', 'junk'])
def test_odd_settings_never_stop_it_starting(app, text):
    app.file.write_text(text)
    app.file.with_suffix(".bak").unlink(missing_ok=True)
    again = Easy()
    again.bring_out("tabby")
    assert again.pet.body.x < 99999 and again.pet.brain.level == "Calm" and again.max_out == 3


def test_first_version_settings_still_work(app):
    app.file.write_text('{"version":1,"x":222,"y":300,"out":true,"level":"Still"}')
    again = Easy()
    again.start()
    assert set(again.out) == {"tabby"} and again.pet.body.x == 222 and again.pet.brain.level == "Still"


def test_three_out_but_never_four(app):
    for pet_id in ("shiba", "ninja-apprentice"):
        app.box(pet_id).click()
    assert len(app.out) == 3
    app.max_out = 2
    app.toggle("shiba")
    app.toggle("shiba")
    assert set(app.out) == {"tabby", "ninja-apprentice"}
    app.box("shiba").click()
    assert "shiba" not in app.out and app.pets_window.word.text().startswith("2 pets are out")
    app.box("tabby").click()
    app.box("shiba").click()
    assert set(app.out) == {"shiba", "ninja-apprentice"} and not app.pets_window.word.text()


def test_everyone_out_comes_back_next_time(app):
    app.toggle("shiba")
    again = Easy()
    again.start()
    assert set(again.out) == {"tabby", "shiba"}


def test_it_stands_on_a_window_and_rides_it(app):
    x = app.pet.body.x
    DESKTOP.append(Window(7, Rect(x - 150, 300, 300, 200)))
    app.watcher.look(1.0)
    app.pet.body.y = 200
    app.pet.let_go()
    land(app)
    assert app.pet.body.host == 7 and app.pet.body.y == 300
    before = app.window.pos()
    DESKTOP[0] = Window(7, Rect(x - 110, 330, 300, 200))
    app.watcher.look(2.0)
    assert app.window.pos() - before == QPoint(40, 30)
    DESKTOP.clear()
    app.watcher.look(3.0)
    assert app.pet.body.state == "air"


def test_the_watcher_hurries_only_when_it_must(app, monkeypatch):
    from petapp.ui import watcher as w
    look, pets = app.watcher, [app.pet]
    app.pet.brain.do("sit", 60)
    app.pet.tick(0.001, 0)
    assert look.pace(100, False, pets) == w.NEVER and look.pace(100, True, pets) == w.RIDING
    look.down, look.pressed = True, 100
    assert look.pace(100.1, True, pets) == w.FAST and look.pace(105, True, pets) == w.RIDING
    app.pet.brain.do("climb", 60)
    assert look.pace(105, False, pets) == w.SEEKING
    app.pet.let_go()
    assert look.pace(105, False, pets) == w.FALLING


def test_nobody_out_means_nothing_runs(app):
    app.send_home("tabby")
    app.watcher.timer.stop()
    app.watcher.beat()
    assert not app.watcher.timer.isActive()


def test_hides_in_full_screen_and_comes_back(app):
    PERSON["full"] = True
    app.look_around()
    assert not app.window.isVisible() and app.tray.why.isVisible() and not app.tray.hide_line.isEnabled()
    assert not app.window.clock.isActive() and not app.window.mouse.isActive()
    app.watcher.beat()
    assert not app.watcher.timer.isActive() or app.watcher.pets() == []
    app.hide_or_show()                        # pressing the shortcut now must not keep it hidden later
    PERSON["full"] = False
    app.look_around()
    assert app.window.isVisible() and not app.tray.why.isVisible()


def test_coming_back_after_its_window_closed(app):
    app.watcher.look(1.0)
    x = app.pet.body.x
    DESKTOP.append(Window(7, Rect(x - 150, 300, 300, 200)))
    app.watcher.look(1.5)
    app.pet.body.y = 200
    app.pet.let_go()
    land(app)
    PERSON["full"] = True
    app.look_around()
    DESKTOP.clear()
    PERSON["full"] = False
    app.look_around()
    assert app.window.isVisible() and app.pet.body.state == "air"


def test_quiet_switched_off_stays_out_in_full_screen(app):
    PERSON["full"] = True
    app.look_around()
    app.tray.quiet_line.trigger()
    assert app.window.isVisible() and store.load(app.file)["quiet"]["on"] is False
    assert Easy().quiet.rules.on is False


def test_hide_shortcut(app):
    app.hide_or_show()
    assert not app.window.isVisible() and app.tray.hide_line.text().startswith("Show all pets")
    app.hide_or_show()
    assert app.window.isVisible() and app.tray.hide_line.text().startswith("Hide all pets")
    app.hide_or_show()
    app.toggle("shiba")                       # asking for a pet shows everyone again
    assert app.window.isVisible() and app.out["shiba"].isVisible()


def test_a_pet_brought_out_in_full_screen_waits(app):
    PERSON["full"] = True
    app.toggle("shiba")
    assert not app.out["shiba"].isVisible()
    PERSON["full"] = False
    app.look_around()
    assert app.out["shiba"].isVisible()


def test_it_taps_when_you_type(app):
    PERSON["keys"] += 3
    app.look_around()
    assert app.pet.player.name == "tap"
    QTest.mouseClick(app.window, Qt.MouseButton.LeftButton, pos=middle(app))
    assert app.pet.player.name == "happy"     # a click still gets an answer


def test_it_sleeps_while_you_are_away_and_greets_you_once(app):
    PERSON["idle"] = 601
    app.look_around()
    assert app.pet.player.name == "sleep"
    PERSON["idle"] = 1
    app.look_around()
    assert app.pet.player.name == "happy"
    app.pet.tick(3.0, 0)
    app.pet.tick(3.0, 0)
    app.look_around()
    assert app.pet.pleased <= 0 and app.pet.mood == ""


def test_hidden_in_chosen_apps(app):
    app.quiet.rules.apps = ["slides"]
    PERSON["app"] = "slides"
    app.look_around()
    assert not app.window.isVisible() and "this app" in app.tray.why.text()
