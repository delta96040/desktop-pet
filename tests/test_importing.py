"""Bringing in pets from every kind of file, including broken and hostile ones."""
import io
import json
import random
import struct
import sys
import time
import zipfile
import zlib

import make_packs as make
import pytest
from PIL import Image

from petapp.engine.pet import Pet
from petapp.engine.world import Rect, World
from petapp.importing import draft as drafts
from petapp.importing.build import build
from petapp.importing.pictures import erase_background, suggest_grid, visible
from petapp.importing.source import Problem
from petapp.pets.library import Library
from petapp.pets.loader import MOVES, load_pet
from petapp.pets.pack import unpack, write_pack


def made(path, folder, **more):
    d = drafts.read(path)
    build(d, folder, {"name": d.name} | more)
    return d, load_pet(folder, "own-x")


def lives(pet):
    """Let it live for five minutes. Any missing or odd move would show."""
    p = Pet(pet.clips, World([Rect(0, 0, 1400, 900)]), 700, 100, pet.half, "Playful", tall=pet.tall, reach=pet.reach, hang_length=pet.hang_length)
    for i in range(6000):
        p.tick(0.05, i * 0.05)
        assert 0 <= p.player.picture < pet.pictures


def feet_on_the_ground(pet):
    """The lowest pixel of its first standing picture is on the ground line."""
    w, h = pet.cell
    c = pet.clips["idle"]
    n = c.first
    return abs(visible(Image.open(pet.sheet).crop((n % 12 * w, n // 12 * h, n % 12 * w + w, n // 12 * h + h)))[3] - c.ground) <= 2


# Shimeji
def test_a_standard_shimeji_zip(tmp_path):
    d, pet = made(make.shimeji(tmp_path / "frog.zip"), tmp_path / "out")
    assert (d.name, d.kind, d.missing) == ("Crazy frog", "shimeji", 0)
    assert set(MOVES) - {"tap"} == set(pet.clips) and {p.move for p in d.parts} >= {"idle", "walk", "sit", "sleep", "climb", "hang", "fall", "held"}
    assert pet.clips["walk"].ms == (240, 240, 240, 240) and pet.clips["climb"].ms == (640, 160, 640)
    assert 105 <= pet.tall <= 111
    lives(pet)


def test_shimeji_pets_face_right_like_ours_and_hold_the_wall(tmp_path):
    _, pet = made(make.shimeji(tmp_path / "frog.zip"), tmp_path / "out")
    sheet = Image.open(pet.sheet)
    w, h = pet.cell
    def cell(n): return sheet.crop((n % 12 * w, n // 12 * h, n % 12 * w + w, n // 12 * h + h))
    idle = cell(pet.clips["idle"].first)
    dark = [x for x in range(w) for y in range(h // 2) if idle.getpixel((x, y))[:3] == (20, 20, 20) and idle.getpixel((x, y))[3] == 255]
    assert min(dark) > w / 2                                  # its eye is on the right
    assert pet.reach < pet.half * 1.2                         # the wall is where its hands are, not where its back is
    hang = pet.clips["hang"]
    assert visible(cell(hang.first))[1] == hang.top and hang.ground > hang.top + 40


def test_a_shimeji_folder_and_a_pack_without_settings(tmp_path):
    folder = tmp_path / "my frog"
    folder.mkdir()
    for name, data in make.shimeji_pictures().items():
        (folder / name).write_bytes(data)
    d, pet = made(folder, tmp_path / "out")
    assert d.name == "My frog" and len(pet.clips["walk"].ms) == 4
    lives(pet)


def test_japanese_settings(tmp_path):
    d, pet = made(make.shimeji(tmp_path / "f.zip", conf={"conf/動作.xml": make.JAPANESE}), tmp_path / "out")
    assert pet.clips["walk"].ms == (240, 360)


def test_missing_pictures_are_counted_and_filled(tmp_path):
    d, pet = made(make.shimeji(tmp_path / "f.zip", without=(11, 13, 21, 40)), tmp_path / "out")
    assert d.missing == 3 and "sit" in pet.clips and "sleep" in pet.clips
    lives(pet)


def test_several_characters_in_one_pack(tmp_path):
    pics = make.shimeji_pictures()
    files = {f"img/{who}/{n}": pics[n] for who, count in (("Ann", 46), ("Bo", 4)) for n in list(pics)[:count]}
    zipped = make.pack(tmp_path / "all.zip", files | {"img/unused/shime1.png": pics["shime1.png"]})
    d = drafts.read(zipped)
    assert d.name == "Ann" and d.others == ["img/Ann", "img/Bo"]
    assert drafts.read(zipped, "img/Bo").name == "Bo"


@pytest.mark.parametrize("xml", [
    '<!DOCTYPE x [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;">]><Mascot><Action Name="Stand">&b;</Action></Mascot>',
    '<!DOCTYPE x [<!ENTITY a SYSTEM "file:///etc/passwd">]><Mascot><Action Name="Stand"><Animation><Pose Image="&a;"/></Animation></Action></Mascot>',
    "<Mascot><Action", "", "\x00\x01\x02", '<Mascot><Action Name="Stand"><Animation><Pose Image="../../../../etc/passwd" ImageAnchor="a,b" Duration="nan"/></Animation></Action></Mascot>',
    '<Mascot><Action Name="Stand"><Animation><Pose Image="/shime1.png" ImageAnchor="1e999,-inf" Duration="-7"/></Animation></Action></Mascot>',
    "<Action>" * 20000])
def test_nasty_settings_fall_back_to_the_standard_ones(tmp_path, xml):
    _, pet = made(make.shimeji(tmp_path / "f.zip", conf={"conf/actions.xml": xml}), tmp_path / "out")
    lives(pet)


# pictures
@pytest.mark.parametrize("ending", ["gif", "png", "webp"])
def test_animations(tmp_path, ending):
    d, pet = made(make.animation(tmp_path / f"happy_blob.{ending}", make.bouncing()), tmp_path / "out")
    assert d.name == "Happy blob" and len(pet.clips["idle"].ms) == 8 and pet.clips["idle"].ms[0] == 90
    lives(pet)


def test_an_animation_on_white_loses_its_background(tmp_path):
    frames = [f.convert("RGB") for f in make.bouncing(back=(255, 255, 255, 255))]
    d, pet = made(make.animation(tmp_path / "a.gif", frames), tmp_path / "out")
    assert Image.open(pet.sheet).getpixel((0, 0))[3] == 0


def test_one_picture_becomes_a_whole_pet(tmp_path):
    make.blob((600, 800), 780, back=(250, 250, 250, 255), eye=14).convert("RGB").save(tmp_path / "Mug.jpg", quality=80)
    d, pet = made(tmp_path / "Mug.jpg", tmp_path / "out")
    assert d.name == "Mug" and set(pet.clips) == set(MOVES) - {"tap"}
    assert 105 <= pet.tall <= 114 and len(pet.clips["idle"].ms) == 8
    assert feet_on_the_ground(pet)
    lives(pet)


def test_backgrounds():
    white = make.blob(back=(255, 255, 255, 255))
    white.paste((255, 255, 255, 255), (60, 70, 68, 78))       # white inside the pet stays
    clear = erase_background(white)
    assert clear.getpixel((2, 2))[3] == 0 and clear.getpixel((64, 74))[3] == 255
    photo = Image.effect_noise((60, 60), 90).convert("RGBA")
    assert erase_background(photo) is photo                   # no plain background, so nothing to remove
    see_through = make.blob()
    assert erase_background(see_through) is see_through


def test_sprite_sheets(tmp_path):
    d, pet = made(make.sheet(tmp_path / "Hero.png"), tmp_path / "out")
    assert d.kind == "sheet" and d.grid == (6, 3) and [len(p.frames) for p in d.parts] == [6, 6, 4]
    assert [p.move for p in d.parts] == ["idle", "walk", "sit"] and feet_on_the_ground(pet)
    lives(pet)
    d.recut(3, 3)
    assert len(d.parts[0].frames) == 3
    d.recut(999, 0)
    assert d.parts
    assert suggest_grid(make.blob()) == (1, 1)


def test_small_pixel_art_stays_crisp(tmp_path):
    im = Image.new("RGBA", (16, 16))
    im.paste((200, 60, 60, 255), (4, 2, 12, 16))
    im.paste((20, 20, 20, 255), (9, 5, 10, 7))
    im.save(tmp_path / "tiny.png")
    _, pet = made(tmp_path / "tiny.png", tmp_path / "out")
    seen = Image.open(pet.big).convert("RGBA").getcolors(10**6)
    assert 105 <= pet.tall <= 114 and pet.cell[1] >= 200 and seen


def test_a_folder_of_named_animations(tmp_path):
    folder = tmp_path / "Pip"
    (folder / "walk").mkdir(parents=True)
    make.animation(folder / "PipIdle.gif", make.bouncing(4))
    make.animation(folder / "pip-sleeping.gif", make.bouncing(5))
    make.animation(folder / "wobble.gif", make.bouncing(3))
    for i in range(1, 12):
        make.blob((64, 64), 64, dx=i % 3).save(folder / "walk" / f"{i}.png")
    d, pet = made(folder, tmp_path / "out")
    assert {p.title: p.move for p in d.parts} == {"pipidle": "idle", "pip-sleeping": "sleep", "wobble": "", "walk": "walk"}
    assert len(pet.clips["walk"].ms) == 11
    lives(pet)


def test_long_animations_are_shortened_but_keep_their_length(tmp_path):
    _, pet = made(make.animation(tmp_path / "long.webp", [make.blob((40, 40), 40, dx=i % 9, eye=i % 7) for i in range(130)], 50), tmp_path / "out")
    assert len(pet.clips["idle"].ms) == 40 and abs(sum(pet.clips["idle"].ms) - 6500) < 60


# broken and hostile
def claims_to_be_huge() -> bytes:
    def chunk(kind, data): return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 100_000, 100_000, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"\0" * 999)) + chunk(b"IEND", b"")


def refuse(path) -> Problem:
    began = time.perf_counter()
    with pytest.raises(Problem) as e:
        drafts.read(path)
    assert time.perf_counter() - began < 8
    assert e.value.title and e.value.text.endswith(".")
    return e.value


def test_a_download_that_stopped_early(tmp_path):
    whole = make.shimeji(tmp_path / "frog-pack.zip").read_bytes()
    (tmp_path / "frog-pack.zip").write_bytes(whole[:len(whole) // 2])
    assert refuse(tmp_path / "frog-pack.zip").title == "frog-pack.zip is incomplete"
    half = make.png(make.blob((300, 300), 290))
    (tmp_path / "a.png").write_bytes(half[:len(half) // 2])
    assert refuse(tmp_path / "a.png").title == "a.png is incomplete"


def test_a_zip_that_unpacks_to_far_too_much(tmp_path):
    zeros = b"\0" * (70 * 1024 * 1024)
    make.pack(tmp_path / "bomb.zip", {"img/a/shime1.png": zeros})
    assert "too big" in refuse(tmp_path / "bomb.zip").title
    make.pack(tmp_path / "many.zip", {f"{i}.png": b"" for i in range(4100)}, zipfile.ZIP_STORED)
    assert "too big" in refuse(tmp_path / "many.zip").title


def test_a_picture_that_claims_to_be_huge(tmp_path):
    (tmp_path / "huge.png").write_bytes(claims_to_be_huge())
    assert "too big" in refuse(tmp_path / "huge.png").title


def test_names_that_try_to_escape_write_nothing(tmp_path):
    inside = tmp_path / "a" / "b"
    inside.mkdir(parents=True)
    pic = make.png(make.blob())
    names = ["../../evil.png", "/tmp/petapp-evil.png", "..\\..\\evil2.png", "C:\\evil3.png", "ok/shime1.png"]
    zipped = make.pack(inside / "x.zip", {n: pic for n in names})
    before = sorted(p for p in tmp_path.rglob("*"))
    made(zipped, inside / "out")
    after = sorted(p for p in tmp_path.rglob("*") if "out" not in p.parts)
    assert after == before and not list(tmp_path.glob("evil*"))


@pytest.mark.skipif(sys.platform == "win32", reason="links need special rights on Windows")
def test_links_out_of_a_folder_are_not_followed(tmp_path):
    (tmp_path / "secret").mkdir()
    (tmp_path / "secret" / "shime1.png").write_bytes(make.png(make.blob()))
    (tmp_path / "pack").mkdir()
    (tmp_path / "pack" / "img").symlink_to(tmp_path / "secret")
    (tmp_path / "pack" / "shime1.png").symlink_to(tmp_path / "secret" / "shime1.png")
    (tmp_path / "pack" / "loop").symlink_to(tmp_path / "pack")
    refuse(tmp_path / "pack")


def test_other_files_get_a_useful_answer(tmp_path):
    (tmp_path / "notes.txt").write_text("hello")
    (tmp_path / "page.png").write_text("<html>not found</html>")
    (tmp_path / "frog.rar").write_bytes(b"Rar!")
    (tmp_path / "empty.zip").write_bytes(b"PK\x05\x06" + b"\0" * 18)
    (tmp_path / "blank").mkdir()
    Image.new("RGBA", (30, 30)).save(tmp_path / "clear.png")
    make.pack(tmp_path / "nested.zip", {"frog.zip": b"PK"})
    locked = bytearray(make.pack(tmp_path / "locked.zip", {"a.png": b"x"}).read_bytes())
    for mark, at in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
        locked[locked.index(mark) + at] |= 1
    (tmp_path / "locked.zip").write_bytes(locked)
    says = {f: refuse(tmp_path / f) for f in ("notes.txt", "page.png", "frog.rar", "empty.zip", "blank", "clear.png", "nested.zip", "locked.zip", "gone.gif")}
    assert "isn't a picture" in says["page.png"].title and "Unpack it" in says["frog.rar"].text
    assert "password" in says["locked.zip"].title and "another packed file" in says["nested.zip"].text


@pytest.mark.parametrize("seed", range(4))
def test_random_damage_never_crashes(tmp_path, seed):
    chance = random.Random(seed)
    goods = [make.shimeji(tmp_path / "s.zip", where="", without=tuple(range(7, 47))), make.animation(tmp_path / "g.gif", make.bouncing(5)),
             make.animation(tmp_path / "w.webp", make.bouncing(4)), make.animation(tmp_path / "a.png", make.bouncing(4)), make.sheet(tmp_path / "h.png")]
    for good in goods:
        data = good.read_bytes()
        for i in range(12):
            bad = bytearray(data)
            for _ in range(chance.choice((1, 3, 40))):
                bad[chance.randrange(len(bad))] = chance.randrange(256)
            file = tmp_path / f"bad{good.suffix}"
            file.write_bytes(bad[:chance.randrange(len(bad))] if i % 4 == 0 else bad)
            try:
                made(file, tmp_path / f"out{i}")
            except Problem:
                pass


# sharing and keeping
@pytest.fixture
def library(tmp_path, monkeypatch):
    monkeypatch.setenv("PETAPP_DATA", str(tmp_path / "data"))
    return Library()


def add(library, tmp_path, name="Crazy frog", owner="mine"):
    file, bench = make.shimeji(tmp_path / "frog.zip"), library.bench()
    build(drafts.read(file), bench, {"name": "x"})
    return library.keep(bench, name, "pink", owner, "Ann")


def test_adding_finding_and_removing(library, tmp_path):
    a, b = add(library, tmp_path), add(library, tmp_path)
    c = add(library, tmp_path, "カエル ../..")
    assert (a, b, c) == ("own-crazy-frog", "own-crazy-frog-2", "own-pet")
    fresh = Library()
    assert [e.id for e in fresh.entries.values()][:3] == ["shiba", "tabby", "little-dragon"] and fresh.entries[c].name == "カエル ../.."
    pet = fresh.entries[a].pet
    assert (pet.name, pet.ink, pet.owner, pet.artist) == ("Crazy frog", "pink", "mine", "Ann")
    bin_ = []
    assert fresh.remove(a, lambda p: bin_.append(p) or True) and len(bin_) == 2 and a not in fresh.entries
    assert not fresh.remove("tabby", lambda p: bin_.append(p) or True) and len(bin_) == 2


def test_repair(library, tmp_path):
    a = add(library, tmp_path)
    folder = library.entries[a].folder
    sheet = Image.open(folder / "sheet.png")
    sheet.crop((0, 0, sheet.width, library.entries[a].pet.cell[1])).save(folder / "sheet.png")
    library.refresh()
    assert library.entries[a].pet is None and "Crazy frog is missing" in library.entries[a].problem and library.can_repair(a)
    library.repair(a)
    assert library.entries[a].pet.name == "Crazy frog"
    (folder / "pet.json").write_text("{")
    library.refresh()
    assert library.entries[a].pet is None
    library.repair(a)
    lives(library.entries[a].pet)


def test_a_pack_survives_the_trip(library, tmp_path):
    pet = library.entries[add(library, tmp_path)].pet
    write_pack(pet, tmp_path / "frog.petpack")
    again = unpack(tmp_path / "frog.petpack", tmp_path / "again")
    assert (again.name, again.clips, again.cell, again.ink, again.artist) == (pet.name, pet.clips, pet.cell, pet.ink, pet.artist)
    assert Image.open(again.sheet).tobytes() == Image.open(pet.sheet).tobytes()
    assert not list(tmp_path.glob("*.part"))


@pytest.mark.parametrize("change", [
    {"cell": [10**9, 1]}, {"points": float("inf")}, {"points": -1}, {"columns": 0}, {"clips": {"idle": {"first": -5, "ms": [1], "ground": 9, "top": 0}}},
    {"clips": {"idle": {"first": 0, "ms": [100] * 500, "ground": 9, "top": 0}}}, {"clips": {}}, {"format": 7}, {"clips": 3}, {"name": None, "cell": [0, 0]}])
def test_hostile_pet_files_are_refused(library, tmp_path, change):
    pet = library.entries[add(library, tmp_path)].pet
    d = json.loads((pet.sheet.parent / "pet.json").read_text()) | change
    make.pack(tmp_path / "x.petpack", {"pet.json": json.dumps(d), "sheet.png": pet.sheet.read_bytes()})
    with pytest.raises(Problem):
        unpack(tmp_path / "x.petpack", tmp_path / "x")


def test_a_pack_keeps_only_what_we_know(library, tmp_path):
    pet = library.entries[add(library, tmp_path)].pet
    d = json.loads((pet.sheet.parent / "pet.json").read_text())
    d |= {"run": "rm -rf", "name": "A\nB" + "x" * 99, "credit": {"link": "javascript:alert(1)", "owner": "me", "artist": "<b>Bo</b>"}}
    make.pack(tmp_path / "x.petpack", {"pet.json": json.dumps(d), "sheet.png": pet.sheet.read_bytes() + b"HIDDEN", "../../run.sh": "x", "a.py": "x"})
    got = unpack(tmp_path / "x.petpack", tmp_path / "x")
    assert (got.link, got.owner, got.artist) == ("", "other", "<b>Bo</b>") and got.name.startswith("A B") and len(got.name) == 28
    assert sorted(p.name for p in (tmp_path / "x").iterdir()) == ["pet.json", "sheet.png"]
    assert "run" not in json.loads((tmp_path / "x/pet.json").read_text()) and b"HIDDEN" not in (tmp_path / "x/sheet.png").read_bytes()


def test_all_thirty_of_our_pets_are_whole(library):
    ours = [e for e in library.entries.values() if not e.own]
    assert [e.pet.number for e in ours] == list(range(1, 31)) and all(e.kind for e in ours)
    for e in ours:
        assert set(e.pet.clips) == set(MOVES) and e.pet.big.is_file(), e.name
        floor = {e.pet.clips[k].ground for k in ("idle", "sit", "sleep", "tap")}
        assert max(floor) - min(floor) <= 14, (e.name, floor)       # nobody sinks or floats when sitting down


def test_our_pets_share_as_png(library, tmp_path):

    write_pack(library.entries["slime"].pet, tmp_path / "Slime.petpack")
    copy = unpack(tmp_path / "Slime.petpack", tmp_path / "out")
    assert copy.sheet.name == "sheet.png" and copy.pictures == library.entries["slime"].pet.pictures
