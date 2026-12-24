"""A .petpack is one pet in one file: a zip with pet.json, sheet.png and big.webp."""
import io
import json
import os
import zipfile
from dataclasses import asdict
from pathlib import Path, PurePosixPath

from PIL import Image

from petapp.importing.pictures import MOST_PIXELS
from petapp.importing.source import Problem, incomplete, open_source, too_big
from petapp.pets.loader import FORMAT, PetError, PetFiles, load_pet, understand

FILES = ("pet.json", "sheet.png", "big.webp")
DAY = (2020, 1, 1, 0, 0, 0)            # so a pack says nothing about when or where it was made


def describe(pet: PetFiles) -> dict:
    """pet.json, written afresh from what we understood."""
    return {"format": FORMAT, "name": pet.name, "number": pet.number, "ink": pet.ink, "shape": pet.shape,
            "cell": list(pet.cell), "columns": pet.columns, "points": pet.points,
            "clips": {k: asdict(c) for k, c in pet.clips.items()},
            "credit": {"artist": pet.artist, "licence": pet.licence, "owner": pet.owner, "link": pet.link}}


def is_pack(path: Path) -> bool:
    if path.suffix.lower() == ".petpack":
        return True
    try:
        with zipfile.ZipFile(path) as z:
            return "pet.json" in z.namelist() and "sheet.png" in z.namelist()
    except (OSError, zipfile.BadZipFile, ValueError, NotImplementedError):
        return False


def as_png(sheet: Path) -> bytes:
    """Our own pets are kept as WebP, but a shared pet always holds a PNG."""
    if sheet.suffix == ".png":
        return sheet.read_bytes()
    out = io.BytesIO()
    with Image.open(sheet) as im:
        im.save(out, "PNG")
    return out.getvalue()


def write_pack(pet: PetFiles, file: Path) -> None:
    fresh = file.with_name(file.name + ".part")
    try:
        with zipfile.ZipFile(fresh, "w") as z:
            def put(name: str, data: bytes, how: int) -> None:
                z.writestr(zipfile.ZipInfo(name, DAY), data, how)
            put("pet.json", json.dumps(describe(pet), ensure_ascii=False).encode(), zipfile.ZIP_DEFLATED)
            put("sheet.png", as_png(pet.sheet), zipfile.ZIP_STORED)
            if pet.big.is_file():
                put("big.webp", pet.big.read_bytes(), zipfile.ZIP_STORED)
        os.replace(fresh, file)
    finally:
        fresh.unlink(missing_ok=True)


def unpack(path: Path, folder: Path) -> PetFiles:
    """Checks a pack and writes a clean copy into folder. Pictures are drawn again, so nothing hides in them."""
    source = open_source(path)
    try:
        inside = {PurePosixPath(n).name: n for n in source if PurePosixPath(n).name in FILES}
        if "pet.json" not in inside or "sheet.png" not in inside:
            raise Problem(f"{path.name} isn't a pet", "Ask the person who shared it for a new copy, or try a different file.")
        try:
            d = json.loads(source.read(inside["pet.json"]))
            if d["format"] != FORMAT:
                raise Problem(f"{path.name} needs a newer version of this app", "Update the app, then open the file again.")
            pet = understand(d, folder / "sheet.png", "new")
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError) as e:
            raise Problem(f"{path.name} is damaged", "Ask for a new copy, or download it again. Nothing else changed.") from e
        folder.mkdir(parents=True, exist_ok=True)
        redraw(source.read(inside["sheet.png"]), "PNG", folder / "sheet.png", path.name)
        if "big.webp" in inside:
            redraw(source.read(inside["big.webp"]), "WEBP", folder / "big.webp", path.name)
    finally:
        source.close()
    (folder / "pet.json").write_text(json.dumps(describe(pet), ensure_ascii=False), "utf-8")
    try:
        return load_pet(folder, "new")
    except PetError as e:
        raise Problem(str(e).rstrip("."), "Ask for a new copy, or download it again. Nothing else changed.") from e


def redraw(data: bytes, kind: str, to: Path, name: str) -> None:
    try:
        with Image.open(io.BytesIO(data), formats=[kind]) as im:
            if im.width * im.height > MOST_PIXELS:
                raise too_big(name)
            clean = Image.new("RGBA", im.size)
            clean.paste(im.convert("RGBA"))
    except (Image.DecompressionBombError, Image.DecompressionBombWarning, MemoryError) as e:
        raise too_big(name) from e
    except (OSError, SyntaxError, ValueError, EOFError, IndexError, KeyError, TypeError, OverflowError) as e:
        raise incomplete(name) from e
    clean.save(to, **({"quality": 90, "method": 4} if kind == "WEBP" else {"optimize": True}))
