import json

import pytest

from petapp import store
from petapp.pets.loader import PetError, load_pet

GOOD = {"format": 1, "name": "Dot", "cell": [10, 10], "columns": 1, "points": 1,
        "clips": {"idle": {"first": 0, "ms": [100], "ground": 9, "top": 0}}}


def test_saves_and_loads(tmp_path):
    f = tmp_path / "s.json"
    store.save(f, {"x": 1})
    store.save(f, {"x": 2})
    assert store.load(f)["x"] == 2 and not (tmp_path / "s.tmp").exists()


def test_damaged_file_falls_back_to_the_backup(tmp_path):
    f = tmp_path / "s.json"
    store.save(f, {"x": 1})
    store.save(f, {"x": 2})
    f.write_text('{"x": 2, "ver')
    assert store.load(f)["x"] == 1


def test_nothing_saved_or_all_damaged_is_empty(tmp_path):
    f = tmp_path / "s.json"
    assert store.load(f) == {}
    f.write_bytes(b"\xff\x00")
    f.with_suffix(".bak").write_text("[]")
    assert store.load(f) == {}


@pytest.mark.parametrize("change", [
    {"format": 99}, {"clips": {}}, {"clips": []}, {"cell": 5}, {"clips": {"idle": {"first": 0, "ms": []}}}, {"points": "big"}])
def test_bad_pets_give_a_plain_message(tmp_path, change):
    (tmp_path / "pet.json").write_text(json.dumps(GOOD | change))
    (tmp_path / "sheet.png").touch()
    with pytest.raises(PetError):
        load_pet(tmp_path, "user:dot")


def test_missing_files(tmp_path):
    with pytest.raises(PetError):
        load_pet(tmp_path / "nowhere", "user:x")
    (tmp_path / "pet.json").write_text(json.dumps(GOOD))
    with pytest.raises(PetError, match="Dot is missing"):
        load_pet(tmp_path, "user:dot")


def test_pets_and_settings_move_to_the_new_name(tmp_path, monkeypatch):
    from petapp import paths
    monkeypatch.delenv("PETAPP_DATA", raising=False)
    monkeypatch.setattr(paths, "user_data_dir", lambda name, appauthor: str(tmp_path / name))
    (tmp_path / "petapp/pets").mkdir(parents=True)
    (tmp_path / "petapp/settings.json").write_text("mine")
    assert paths.user_data() == tmp_path / "AnyPets"
    assert (tmp_path / "AnyPets/settings.json").read_text() == "mine" and not (tmp_path / "petapp").exists()
    (tmp_path / "petapp").mkdir()                 # never over what is already there
    assert paths.user_data() == tmp_path / "AnyPets" and (tmp_path / "AnyPets/settings.json").read_text() == "mine"


def test_one_version_number_everywhere():
    import tomllib
    from petapp import __version__
    from pathlib import Path
    project = tomllib.loads((Path(__file__).resolve().parent.parent / "pyproject.toml").read_text("utf-8"))["project"]
    assert project["version"] == __version__
