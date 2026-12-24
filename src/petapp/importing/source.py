"""Reads a folder, a zip or a single file, with limits. Nothing is ever unpacked onto the disk."""
import os
import zipfile
import zlib
from pathlib import Path, PurePosixPath

MB = 1024 * 1024
MOST_FILES, ONE_FILE, ALL_FILES = 4000, 64 * MB, 400 * MB


class Problem(Exception):
    """Why a file can't be used, written for the user: what happened, then what to do."""

    def __init__(self, title: str, text: str) -> None:
        super().__init__(f"{title}. {text}")
        self.title, self.text = title, text


def incomplete(name: str) -> Problem:
    return Problem(f"{name} is incomplete", "The download probably stopped early. Download it again, then drop it here. Nothing else changed.")


def too_big(name: str) -> Problem:
    return Problem(f"{name} is too big", "It holds far more than a pet needs, so it wasn't opened. Try a smaller file.")


class Source:
    """names are labels with forward slashes. They are never used as places on the disk."""

    def __init__(self, title: str, names: dict[str, object]) -> None:
        if len(names) > MOST_FILES:
            raise too_big(title)
        self.title, self.names, self.spent = title, names, 0

    def __iter__(self):
        return iter(self.names)

    def read(self, name: str) -> bytes:
        data = self._read(self.names[name], ONE_FILE + 1)
        self.spent += len(data)
        if len(data) > ONE_FILE or self.spent > ALL_FILES:
            raise too_big(self.title)
        return data

    def _read(self, where, most: int) -> bytes:
        raise NotImplementedError

    def close(self) -> None: ...


class Folder(Source):
    def __init__(self, path: Path) -> None:
        names: dict[str, object] = {}
        for here, folders, files in os.walk(path):          # doesn't follow links to other folders
            folders[:] = sorted(f for f in folders if not f.startswith("."))
            for f in sorted(files):
                full = Path(here, f)
                if not f.startswith(".") and full.is_file() and not full.is_symlink():
                    names[full.relative_to(path).as_posix()] = full
            if len(names) > MOST_FILES:
                raise Problem(f"{path.name} holds too many files", "Choose the folder of one pet, not the folder around it.")
        super().__init__(path.name, names)

    def _read(self, where: Path, most: int) -> bytes:
        with open(where, "rb") as f:
            return f.read(most)


class OneFile(Folder):
    def __init__(self, path: Path) -> None:
        Source.__init__(self, path.name, {path.name: path})


class Zip(Source):
    def __init__(self, path: Path) -> None:
        try:
            self.zip = zipfile.ZipFile(path)
        except (zipfile.BadZipFile, EOFError, ValueError, NotImplementedError) as e:
            raise incomplete(path.name) from e
        inside = [i for i in self.zip.infolist() if not i.is_dir()]
        if any(i.flag_bits & 1 for i in inside):
            self.zip.close()
            raise Problem(f"{path.name} has a password", "Unpack it first, then drop the folder here.")
        names = {i.filename.replace("\\", "/"): i for i in inside[:MOST_FILES + 1]}
        super().__init__(path.name, {n: i for n, i in names.items()
                                     if "__MACOSX" not in n and not PurePosixPath(n).name.startswith(".")})

    def _read(self, where: zipfile.ZipInfo, most: int) -> bytes:
        try:
            with self.zip.open(where) as f:
                return f.read(most)                # stops here, whatever size the file claims to be
        except (zipfile.BadZipFile, zlib.error, EOFError, OSError, NotImplementedError, RuntimeError, ValueError) as e:
            raise incomplete(self.title) from e

    def close(self) -> None:
        self.zip.close()


OTHER_ARCHIVES = {".rar", ".7z", ".gz", ".tar", ".tgz", ".xz"}


def open_source(path: Path) -> Source:
    try:
        if path.is_dir():
            return Folder(path)
        if path.suffix.lower() in OTHER_ARCHIVES:
            raise Problem(f"{path.name} is packed in a way this app can't read", "Unpack it first, then drop the folder here.")
        with open(path, "rb") as f:
            start = f.read(4)
        if start[:2] == b"PK" or path.suffix.lower() in (".zip", ".petpack"):
            return Zip(path)
        return OneFile(path)
    except OSError as e:
        raise Problem(f"{path.name} can't be opened", "It may have been moved, or this app may not be allowed to read it.") from e
