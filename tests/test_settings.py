"""Personality, settings, first launch and community, used through the real windows."""
import http.server
import json
import threading
import time

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog
from test_window import PLAYED, Easy, app, middle  # noqa: F401

from petapp import store
from petapp.features import community
from petapp.pets import natures
from petapp.pets.pack import write_pack
from petapp.platform import system
from petapp.platform.base import Keys
from petapp.ui import community_window, more_window
from petapp.ui.community_window import small_picture
from petapp.ui.nature_window import LinesDialog
from petapp.ui.settings_window import AppsDialog


def saved(app):
    app.save()
    return store.load(app.file)


def wait(until, secs=8):
    end = time.monotonic() + secs
    while not until() and time.monotonic() < end:
        QApplication.processEvents()
        time.sleep(0.005)
    assert until()


# personality
def test_sliders_act_at_once_and_reset_brings_the_original_back(app):
    app.open_nature("tabby")
    w, tall, wide = app.nature_window, app.pet.tall, app.window.width()
    assert w.windowTitle() == "Tabby's settings" and not w.reset.isEnabled() and w.sliders["clinginess"].value() == 70
    w.sliders["size"].setValue(100)
    w.sliders["speed"].setValue(100)
    w.sliders["energy"].setValue(5)
    assert app.pet.tall == pytest.approx(tall * 1.6) and app.window.width() > wide and app.pet.brain.nature.pace == pytest.approx(1.7)
    assert w.word.text().startswith("Tabby naps most of the day") and w.reset.isEnabled()
    f = app.window.feet()
    assert app.window.y() + f.y() == pytest.approx(app.pet.body.y, abs=1)            # still standing on the floor
    assert app.window.solid(QPoint(app.window.width() // 2, int(f.y()) - 60))
    assert saved(app)["pets"]["tabby"]["nature"]["size"] == 100
    again = Easy()
    again.bring_out("tabby")
    assert again.pet.tall == pytest.approx(tall * 1.6)
    w.reset.click()
    assert app.pet.tall == pytest.approx(tall) and "nature" not in saved(app)["pets"]["tabby"] and w.sliders["size"].value() == 50


def test_choices_survive_going_home_and_a_pet_in_its_box_can_be_changed(app):
    app.open_nature("slime")
    app.nature_window.sliders["mischief"].setValue(99)
    app.set_sounds("tabby", True)
    app.send_home("tabby")
    app.toggle("tabby")
    app.toggle("slime")
    assert app.window.sounds and app.out["slime"].pet.brain.nature.mischief == 99


def test_sounds_only_when_switched_on(app):
    PLAYED.clear()
    QTest.mouseClick(app.window, Qt.MouseButton.LeftButton, pos=middle(app))
    assert not PLAYED
    app.open_nature("tabby")
    app.nature_window.sounds.click()
    PLAYED.clear()
    QTest.mouseClick(app.window, Qt.MouseButton.LeftButton, pos=middle(app))
    assert PLAYED == ["cheer"]


def test_editing_what_it_says(app):
    app.open_nature("tabby")
    d = LinesDialog(app, "tabby", app.nature_window)
    d.text.setPlainText("  Hello there \n\nSecond line\n" + "x" * 200)
    d.save()
    assert app.lines_of("tabby") == ("Hello there", "Second line", "x" * 60)
    app.set_nature("tabby", app.nature_of("tabby"))
    LinesDialog(app, "tabby", app.nature_window).originals()
    assert app.lines_of("tabby") == natures.lines(2)


def test_a_pet_speaks_for_itself(app):
    from petapp.engine.quiet import Signals, Verdict
    app.toggle("frog")
    app.set_lines("tabby", [])
    app.set_nature("frog", natures.nature(12).changed({"chattiness": 100}))
    for _ in range(400):
        app.desk.tick(1.0, Signals(0, 5.0), Verdict(), time.time())
        if app.desk.now_showing:
            break
    m = app.desk.now_showing
    assert m and m.kind == "chat" and m.text in natures.lines(12) and app.desk.holder is app.out["frog"]


def test_change_pet_takes_the_same_place(app):
    app.pet.body.x, app.max_out = 400, 1
    next(i for i in app.own_items("tabby") if i.text == "Change pet").action()
    assert "takes Tabby's place" in app.pets_window.word.text()
    app.box("frog").click()
    assert list(app.out) == ["frog"] and app.out["frog"].pet.body.x == pytest.approx(400) and not app.swapping


# settings
def test_every_switch_does_its_job(app, monkeypatch):
    asked = []
    monkeypatch.setattr(system, "at_login", lambda: bool(asked and asked[-1]))
    monkeypatch.setattr(system, "set_at_login", lambda on: asked.append(on) or True)
    app.open_settings()
    w = app.settings_window
    for switch, name in ((w.full, "full_screen"), (w.typing, "typing"), (w.quiet, "on")):
        switch.click()
        assert getattr(app.quiet.rules, name) is False and saved(app)["quiet"][name] is False
    assert not w.sub.isEnabled() and w.word.text().startswith("Lively")
    app.switch_quiet(True)
    assert w.quiet.isChecked() and w.sub.isEnabled()                 # changed from the menu, seen here
    w.nudges["water"].click()
    assert app.desk.nudges.on == ["water"]
    w.login.click()
    assert asked == [True] and w.login.isChecked() and w.note.isHidden()
    monkeypatch.setattr(system, "set_at_login", lambda on: False)
    w.login.click()
    assert w.login.isChecked() and not w.note.isHidden()
    w.most.setCurrentIndex(w.most.findText("5"))
    w.most.activated.emit(w.most.currentIndex())
    assert app.max_out == 5 and saved(app)["max_out"] == 5


def test_choosing_apps_to_hide_in(app, monkeypatch):
    monkeypatch.setattr(system, "running_apps", lambda: [("a.b.Draw", "Draw"), ("a.b.Code", "Code")])
    app.quiet.rules.apps = []
    app.open_settings()
    d = AppsDialog(app, app.settings_window)
    d.switches["a.b.Code"].click()
    assert app.quiet.rules.apps == ["a.b.Code"] and saved(app)["quiet"]["apps"] == ["a.b.Code"]
    d.switches["a.b.Code"].click()
    assert app.settings_window.apps.word.text() == "Stay hidden in chosen apps"


def test_changing_the_shortcut(app, monkeypatch):
    app.open_settings()
    b, held = app.settings_window.keys, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier
    first, taken = app.keys, []
    b.click()
    b.take(Qt.Key.Key_K, Qt.KeyboardModifier.ControlModifier, 40)     # would take over a shortcut other apps use
    assert app.keys == first
    b.take(Qt.Key.Key_K, held, 40)
    assert app.keys.code == 40 and app.keys.text.endswith("K") and b.text() == app.keys.text
    assert Keys.read(saved(app)["hotkey"]) == app.keys and app.keys.text in app.tray.hide_line.text()
    monkeypatch.setattr(system, "hide_hotkey", lambda pressed, keys: taken.append(keys) or keys.code != 1)
    b.click()
    b.take(Qt.Key.Key_S, held, 1)
    assert app.keys.code == 40 and taken[-1].code == 40               # the old one is back in place
    assert Keys.read({"code": 1, "mods": "x", "text": "a"}) is None and Keys.read([1]) is None


# first launch
def test_first_launch(app, tmp_path, monkeypatch):
    monkeypatch.setenv("PETAPP_DATA", str(tmp_path / "new"))
    new = Easy()
    new.start()
    w = new.welcome_window
    assert not new.out and w.isVisible() and w.pages.currentIndex() == 0
    w.boxes["bolt"].click()
    w.boxes["frog"].click()                                           # a second click while the box opens
    assert list(new.out) == ["bolt"]
    wait(lambda: w.pages.currentIndex() == 1)
    assert w.title.text() == "Bolt is out" and new.keys.text in w.tips[2][0].text()
    w.go_back()
    assert not new.out and w.pages.currentIndex() == 0
    w.boxes["slime"].click()
    w.close()
    new.save()
    later = Easy()
    later.start()
    assert list(later.out) == ["slime"] and later.welcome_window is None
    for a in (new, later):
        a.link.close()
        for i in list(a.out):
            a.send_home(i)


def test_opening_the_app_always_shows_something(app, tmp_path, monkeypatch):
    monkeypatch.setenv("PETAPP_DATA", str(tmp_path / "old"))
    (tmp_path / "old").mkdir()
    file = tmp_path / "old/settings.json"
    for text, seen in (('{"version": 1, "x": 473.9, "y": 956, "out": false, "level": "Calm"}', "welcome_window"),
                       ('{"version": 2, "pets": {"frog": {"out": false}}}', "pets_window")):
        file.write_text(text)
        a = Easy()
        a.start()
        assert not a.out and getattr(a, seen).isVisible()
        a.link.close()
        getattr(a, seen).close()


def test_says_so_when_full_screen_hides_the_new_pet(app, tmp_path, monkeypatch):
    monkeypatch.setattr(system, "full_screen", lambda: True)
    app.open_welcome()
    w = app.welcome_window
    w.boxes["frog"].click()
    wait(lambda: w.pages.currentIndex() == 1)
    assert w.title.text() == "Frog is hiding" and not app.out["frog"].isVisible()
    app.open_pets()
    app.box("slime").click()
    assert "Slime is out, but hides" in app.pets_window.word.text()
    w.anyway.click()
    assert w.title.text() == "Frog is out" and app.out["frog"].isVisible() and w.anyway.isHidden()
    assert saved(app)["quiet"]["full_screen"] is False


# community
@pytest.fixture
def server(app, tmp_path, monkeypatch):
    """A small web server on this computer, in place of GitHub."""
    folder = tmp_path / "web"
    folder.mkdir()

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a):
            super().__init__(*a, directory=str(folder))

        def log_message(self, *a):
            pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    monkeypatch.setattr(community, "BASE", f"http://127.0.0.1:{s.server_port}/")
    yield folder
    s.shutdown()


def title(w):
    n = w.notice.findChild(community_window.Notice)
    return n.title.text() if n and w.pages.currentWidget() is w.notice else ""


def test_getting_a_shared_pet(app, server):
    frog = app.library.entries["frog"]
    write_pack(frog.pet, server / "pond-frog.petpack")
    (server / "bad-one.petpack").write_bytes(b"not a pet")
    (server / "pets.json").write_text(json.dumps({"format": 1, "pets": [
        {"id": "pond-frog", "name": "Pond frog", "by": "Ann", "ink": "pink"}, {"id": "bad-one", "name": "Bad one"},
        {"id": "gone", "name": "Gone"}, {"id": "../../etc/passwd", "name": "Sneaky"}, "junk", {"id": "x"}]}))
    app.open_community()
    w = app.community_window
    wait(lambda: len(w.shelf.boxes) == 3)
    good, bad, gone = w.shelf.boxes
    good.button.click()
    wait(lambda: good.button.text() == "Added")
    e = app.library.entries["own-pond-frog"]
    assert e.pet.owner == "free" and e.name == "Pond frog" and "own-pond-frog" not in app.out
    for b, word in ((bad, "damaged"), (gone, "downloaded")):
        b.button.click()
        wait(lambda b=b: b.button.text() == "Get" and b.button.isEnabled())
        assert word in w.word.text()
    assert len([e for e in app.library.entries.values() if e.own]) == 1


def test_when_the_community_cant_be_shown(app, server, monkeypatch):
    app.open_community()
    w = app.community_window
    wait(lambda: title(w) == "The community isn't open yet")
    (server / "pets.json").write_text('{"format": 1, "pets": []}')
    w.load()
    wait(lambda: title(w) == "No one has shared a pet yet")
    for text in ("[]", "{}", "junk", '{"format": 9, "pets": []}'):
        (server / "pets.json").write_text(text)
        w.load()
        wait(lambda: title(w) == "Can't reach the community")
    (server / "pets.json").write_bytes(b" " * (community.LIST_LIMIT + 10))
    w.load()
    wait(lambda: title(w) == "Can't reach the community")
    monkeypatch.setattr(community, "BASE", "http://127.0.0.1:9/")
    w.load()
    wait(lambda: title(w) == "Can't reach the community")


def test_nothing_goes_online_until_community_is_opened(app):
    app.open_pets()
    app.open_settings()
    app.open_more()
    assert app.community_window is None


def test_odd_pictures_are_left_out(app):
    assert small_picture(None).isNull() and small_picture(b"RIFF1234WEBPVP8X").isNull() and small_picture(b"\x89PNG\r\n\x1a\n").isNull()


def test_sharing_your_own(app, server, tmp_path, monkeypatch):
    opened = []
    monkeypatch.setattr(community_window.QDesktopServices, "openUrl", lambda url: opened.append(url.toString()))
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a: (str(tmp_path / "out.petpack"), ""))
    (server / "pets.json").write_text('{"format": 1, "pets": []}')
    write_pack(app.library.entries["frog"].pet, tmp_path / "f.petpack")
    from petapp.pets.pack import unpack
    app.library.keep(unpack(tmp_path / "f.petpack", app.library.bench() / "p").sheet.parent, "Mine", "teal", "mine", "Me")
    app.open_community()
    w = app.community_window
    assert w.share.text() == "Save as a file" and w.mine.currentText() == "Mine"
    wait(lambda: w.open_now)
    assert w.share.text() == "Share it"
    w.who.button(2).click()
    assert not w.share.isEnabled() and "Only its owner" in w.why.text()
    w.who.button(0).click()
    w.share.click()
    assert (tmp_path / "out.petpack").stat().st_size > 1000 and opened == [community.SHARE]


def test_links_open_in_the_browser(app, monkeypatch):
    opened = []
    monkeypatch.setattr(more_window.QDesktopServices, "openUrl", lambda url: opened.append(url.toString()))
    app.open_more()
    for b in app.more_window.buttons:
        b.click()
    assert opened == [a[3] for a in community.ARTISTS] and all(u.startswith("https://") for u in opened)


# drawn or toy
def test_the_look_changes_at_once_everywhere_and_is_remembered(app):
    app.open_settings()
    app.open_pets()
    app.open_nature("tabby")
    app.open_welcome()
    app.open_focus()
    w, pet, drawn = app.window, app.pet, app.window.sheet.cacheKey()
    assert w.files.sheet.parent.parent.name == "pets" and app.settings_window.look.currentText() == "Drawn"
    pet.player.play("idle")
    while pet.player.index < 11:                 # further than a drawn clip goes
        pet.player.advance(pet.player.due)
    at, tall = (pet.body.x, pet.body.y), pet.tall
    app.settings_window.look.setCurrentIndex(1)
    app.settings_window.look.activated.emit(1)
    assert w.files.sheet.parent.parent.name == "toys" and w.sheet.cacheKey() != drawn and app.pet is pet
    assert pet.player.name == "idle" and (pet.body.x, pet.body.y) == at and pet.tall == pytest.approx(tall, rel=0.06)
    for shown in (app.pets_window.boxes["frog"].file, app.welcome_window.boxes["frog"].file, app.nature_window.stage.pet.sheet,
                  app.settings_window.stage.pet.sheet, app.focus_window.picture.file):
        assert shown.parent.parent.name == "toys"
    assert saved(app)["look"] == "toy"
    again = Easy()
    assert again.library.style == "toy" and again.library.entries["tabby"].folder.parent.name == "toys"
    app.set_look("drawn")
    pet.player.play("sleep")
    pet.player.advance(9)
    app.grab = w.grab()                           # still draws
    assert w.files.sheet.parent.parent.name == "pets" and saved(app)["look"] == "drawn"


@pytest.mark.parametrize("odd", [7, "3d", None, ["toy"]])
def test_an_odd_look_means_drawn(app, odd):
    app.save()
    data = json.loads(app.file.read_text()) | {"look": odd}
    app.file.write_text(json.dumps(data))
    assert Easy().library.style == "drawn"


def test_both_looks_have_the_same_pets_and_moves(app):
    from petapp.pets.library import Library
    drawn, toy = Library("drawn").entries, Library("toy").entries
    assert list(drawn) == list(toy) and len(drawn) == 30
    for i, d in drawn.items():
        t = toy[i].pet
        assert (d.pet.name, d.pet.number, set(d.pet.clips)) == (t.name, t.number, set(t.clips)) and d.pet.big.is_file(), i
        assert d.pet.tall == pytest.approx(t.tall, rel=0.06) and d.pet.hang_length == pytest.approx(t.hang_length, rel=0.08), i
        assert d.pet.pictures < 0.6 * t.pictures, i


# the size of every pet
def test_every_pet_changes_size_at_once_and_it_is_remembered(app):
    app.toggle("frog")
    frog, tabby = app.out["frog"].pet, app.pet
    was, x = (frog.tall, tabby.tall), tabby.body.x
    app.open_settings()
    s = app.settings_window.size_by
    assert s.value() == 50
    s.setValue(100)
    assert (frog.tall, tabby.tall) == pytest.approx((was[0] * 2, was[1] * 2)) and tabby.body.x == x
    f = app.window.feet()
    assert app.window.y() + f.y() == pytest.approx(tabby.body.y, abs=1)              # still on the floor
    s.setValue(0)
    assert tabby.tall == pytest.approx(was[1] / 2)
    app.open_nature("tabby")                      # its own size counts on top
    app.nature_window.sliders["size"].setValue(100)
    assert tabby.tall == pytest.approx(was[1] * 1.6 / 2) and frog.tall == pytest.approx(was[0] / 2)
    s.setValue(100)
    assert tabby.tall == pytest.approx(was[1] * 2.5)                                 # never larger than this
    app.set_look("toy")
    assert tabby.tall == pytest.approx(was[1] * 2.5, rel=0.06)
    assert saved(app)["size"] == 100 and Easy().size == 100


@pytest.mark.parametrize("odd,size", [(-5, 0), (900, 100), ("big", 50), (None, 50), (True, 50)])
def test_an_odd_size_is_put_right(app, odd, size):
    app.save()
    app.file.write_text(json.dumps(json.loads(app.file.read_text()) | {"size": odd}))
    assert Easy().size == size
