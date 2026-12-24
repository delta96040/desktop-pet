"""The Pets window and "Add a pet", used the way a person would."""
import json
import shutil
import time
from pathlib import Path

import make_packs as make
import pytest
from PIL import Image
from PySide6.QtCore import QMimeData, QPoint, QPointF, Qt, QUrl
from PySide6.QtGui import QDropEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog
from test_window import app  # noqa: F401

from petapp.pets.pack import unpack
from petapp.ui import pets_window


def wait(until, secs=10):
    end = time.monotonic() + secs
    while not until() and time.monotonic() < end:
        QApplication.processEvents()
        time.sleep(0.005)
    assert until()


def opened(app, path):
    app.open_add(path)
    w = app.add_window
    wait(lambda: w.pages.currentIndex() == 1 and w.go.isEnabled())
    return w


def bench_count(app):
    return len(list((app.file.parent / "making").glob("*")))


def names(app):
    return [b.name for b in app.pets_window.shelf.boxes]


def test_filters_and_search(app):
    app.open_pets()
    w = app.pets_window
    assert names(app)[:3] == ["Shiba", "Tabby", "Little dragon"] and names(app)[-1].startswith("Drop a picture")
    assert [b.text() for b in w.filters.buttons()] == ["All", "Out now", "Animals", "Anime", "Games", "Stories", "Famous"]
    w.filters.buttons()[3].click()
    assert names(app) == ["Ninja apprentice", "Gizmo hedgehog", "Storm monk", "Shift kid", "Thunder monk", "Bolt"]
    w.filters.buttons()[0].click()
    w.find.setText("  TAB")
    assert names(app) == ["Tabby"]
    w.find.setText("zzz")
    assert not names(app) and w.word.text().startswith('No pet called "zzz"')
    w.find.clear()
    w.filters.buttons()[1].click()
    assert names(app) == ["Tabby"]
    app.send_home("tabby")
    assert w.notice.findChild(pets_window.Notice).title.text() == "Every pet is in its box"
    w.notice.findChild(pets_window.Notice).buttons[0].click()
    assert len(names(app)) == 31


def test_the_shelf_fits_any_width_and_the_keys_work(app):
    app.open_pets()
    w = app.pets_window
    for width in (720, 1080, 1700):
        w.resize(width, 600)
        QApplication.processEvents()
        for b in w.shelf.boxes:
            assert b.x() >= 0 and b.geometry().right() <= w.shelf.width()
    first, second = w.shelf.boxes[:2]
    first.setFocus()
    w.shelf.focusWidget() is first and QTest.keyClick(w.shelf, Qt.Key.Key_Right)
    assert second.accessibleName() == "Tabby" and second.accessibleDescription() == "On your desktop"


def test_adding_a_shimeji_pack(app, tmp_path):
    w = opened(app, make.shimeji(tmp_path / "crazy_frog.zip"))
    assert w.name.text() == "Crazy frog" and w.owner == "other" and w.preview.home and not w.part_box.isVisibleTo(w)
    assert w.found.text().startswith("In the file: stand, walk, sit, sleep, picked up, fall, climb, hang.")
    assert len(w.move_group.buttons()) == 9 and bench_count(app) == 1
    w.move_group.buttons()[1].click()
    assert w.preview.player.name == "walk"
    w.name.setText("Sir Hops")
    w.artist.setText("Ann")
    w.inks.buttons()[2].click()
    w.go.click()
    pet = app.library.entries["own-sir-hops"].pet
    assert (pet.name, pet.owner, pet.artist, pet.ink) == ("Sir Hops", "other", "Ann", "red") and bench_count(app) == 0
    assert not w.isVisible() and app.pets_window.word.text().startswith("Sir Hops is on the shelf")
    app.box("own-sir-hops").click()
    assert app.out["own-sir-hops"].isVisible()
    app.save()
    assert json.loads(app.file.read_text())["pets"]["own-sir-hops"]["out"] is True


def test_turning_it_around_and_choosing_moves(app, tmp_path):
    w = opened(app, make.sheet(tmp_path / "hero.png"))
    assert (w.cols.value(), w.rows.value()) == (6, 3) and w.part_box.isVisibleTo(w)
    before = Image.open(w.preview.pet.sheet).tobytes()
    w.turn.click()
    wait(lambda: w.go.isEnabled())
    assert Image.open(w.preview.pet.sheet).tobytes() != before
    w.set_move(w.draft.parts[2], "walk")
    assert [p.move for p in w.draft.parts] == ["idle", "", "walk"]
    wait(lambda: len(w.preview.pet.clips["walk"].ms) == 4 and w.go.isEnabled())
    w.cols.setValue(3)
    wait(lambda: len(w.preview.pet.clips["idle"].ms) in (3, 8) and w.go.isEnabled() and not w.later.isActive())
    assert bench_count(app) == 1
    w.close()
    assert bench_count(app) == 0


def test_several_characters(app, tmp_path):
    pics = make.shimeji_pictures()
    zipped = make.pack(tmp_path / "all.zip", {f"img/{who}/{n}": d for who in ("Ann", "Bo") for n, d in list(pics.items())[:12]})
    w = opened(app, zipped)
    assert w.which.isVisibleTo(w) and w.name.text() == "Ann"
    w.which.setCurrentIndex(1)
    w.which.activated.emit(1)
    wait(lambda: w.name.text() == "Bo" and w.go.isEnabled())
    assert w.which.currentText() == "Bo"


def test_a_broken_file_says_why(app, tmp_path):
    whole = make.shimeji(tmp_path / "frog-pack.zip").read_bytes()
    (tmp_path / "frog-pack.zip").write_bytes(whole[:9000])
    app.open_add(tmp_path / "frog-pack.zip")
    w = app.add_window
    wait(lambda: hasattr(w.inside, "title"))
    assert w.inside.title.text() == "frog-pack.zip is incomplete" and w.pages.currentIndex() == 0 and bench_count(app) == 0


def test_dropping_a_file_on_the_shelf(app, tmp_path):
    app.open_pets()
    data = QMimeData()
    data.setUrls([QUrl.fromLocalFile(str(make.animation(tmp_path / "a.gif", make.bouncing(4))))])
    app.pets_window.dropEvent(QDropEvent(QPointF(5, 5), Qt.DropAction.CopyAction, data, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
    wait(lambda: app.add_window and app.add_window.pages.currentIndex() == 1)
    assert app.add_window.owner == "mine" and not app.add_window.artist.isVisibleTo(app.add_window)


def menu_of(app, monkeypatch, pet_id):
    seen = []
    monkeypatch.setattr(pets_window, "show_menu", lambda _w, items, _at: seen.extend(items))
    app.pets_window.menu(pet_id, QPoint())
    return {i.text: i.action for i in seen if i.text}


def put_on_shelf(app, tmp_path, owner):
    w = opened(app, make.shimeji(tmp_path / "frog.zip"))
    next(b for b in w.owners.buttons() if b.property("owner") == owner).click()
    w.name.setText("Frog")
    w.go.click()


def test_sharing_only_what_may_be_shared(app, tmp_path, monkeypatch):
    put_on_shelf(app, tmp_path, "other")
    put_on_shelf(app, tmp_path, "mine")
    assert "Save as a file to share" not in menu_of(app, monkeypatch, "own-frog")
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a: (str(tmp_path / "out"), ""))
    menu_of(app, monkeypatch, "own-frog-2")["Save as a file to share"]()
    assert unpack(tmp_path / "out.petpack", tmp_path / "look").name == "Frog"
    assert "Move to the Trash" not in menu_of(app, monkeypatch, "tabby")
    # and someone else opens it
    app.heard({"do": "open", "path": str(tmp_path / "out.petpack")})
    w = app.add_window
    wait(lambda: w.pages.currentIndex() == 1 and w.go.isEnabled())
    assert w.is_pack and not w.asking.isVisibleTo(w) and "You can share it too" in w.credit.text() and w.owner == "free"
    w.go.click()
    assert app.library.entries["own-frog-3"].pet.owner == "free"


def test_throwing_away_and_repairing(app, tmp_path, monkeypatch):
    put_on_shelf(app, tmp_path, "mine")
    folder = app.library.entries["own-frog"].folder
    (folder / "sheet.png").write_bytes(b"")
    app.library.refresh()
    app.pets_changed()
    app.box("own-frog").click()
    said = app.pets_window.notice.findChild(pets_window.Notice)
    assert said.title.text() == "Frog is missing its pictures"
    said.buttons[0].click()
    assert app.library.entries["own-frog"].pet and app.pets_window.word.text() == "Frog is repaired."
    app.box("own-frog").click()
    gone = []
    monkeypatch.setattr(pets_window.QFile, "moveToTrash", lambda p: gone.append(p) or shutil.rmtree(p, ignore_errors=True) or True)
    app.pets_window.throw_away("own-frog")
    assert "own-frog" not in app.out and "own-frog" not in app.library.entries and len(gone) == 2
    assert "own-frog" not in json.loads(app.file.read_text())["pets"]


def test_a_pet_whose_files_vanished_is_skipped_at_start(app, tmp_path):
    put_on_shelf(app, tmp_path, "mine")
    app.box("own-frog").click()
    app.save()
    shutil.rmtree(app.library.entries["own-frog"].folder)
    again = type(app)()
    again.start()
    assert set(again.out) == {"tabby"}
    again.link.close()
    assert not list(Path(app.file.parent / "making").glob("*"))


def test_nothing_in_the_form_is_squashed(app, tmp_path):
    for path in (make.shimeji(tmp_path / "frog.zip"), make.sheet(tmp_path / "hero.png")):
        w = opened(app, path)
        for _ in range(5):
            QApplication.processEvents()
        parts = [x for x in (w.name, w.artist, w.asking, *w.inks.buttons(), *w.owners.buttons()) if x.isVisibleTo(w)]
        assert all(x.height() >= x.sizeHint().height() for x in parts), [(type(x).__name__, x.height(), x.sizeHint().height()) for x in parts]
        w.start_over()
