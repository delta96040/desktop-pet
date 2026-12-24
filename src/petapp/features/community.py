"""The list of shared pets. It lives in our GitHub repository and is read only when Community is opened."""
import json
import re
from dataclasses import dataclass

from petapp.pets import labels
from petapp.pets.loader import line

BASE = "https://raw.githubusercontent.com/delta96040/desktop-pet/main/community/"
SHARE = "https://github.com/delta96040/desktop-pet/issues/new?template=share-a-pet.md"
LIST_LIMIT, PICTURE_LIMIT, PET_LIMIT = 1_000_000, 1_000_000, 25_000_000     # bytes
MOST = 400

ARTISTS = (
    ("Cachomon", "Games, monsters, animals", "Free, some for supporters. Has an adult section, off by default", "https://www.cachomon.com/"),
    ("Requital", "Pixel platform heroes", "Pay what you want", "https://requital.itch.io/"),
    ("Akkanen", "Virtual streamers", "Free", "https://akkanen.itch.io/"),
    ("Lance_Vanillawafflecone", "Sweet-themed fantasy", "Free", "https://lancewafflecone.itch.io/"),
    ("honeybomb", "Role-playing games", "Free", "https://honeybomb2367.itch.io/"),
    ("bone", "Role-playing games", "Pay what you want", "https://sutured.itch.io/"),
    ("Lilwoofs", "Web cartoons", "Free", "https://lilwoofsart.itch.io/"),
    ("B0bbl3xT3a", "Anime", "Free", "https://www.deviantart.com/b0bbl3xt3a"),
    ("Shimeji Mascot", "Anime and manga", "Free and paid", "https://www.shimejimascot.com/"),
    ("More on itch.io", "Many artists", "Free", "https://itch.io/games/free/tag-shimeji"))


@dataclass(frozen=True)
class Shared:
    id: str
    name: str
    by: str
    ink: str
    shape: str

    @property
    def picture(self) -> str:
        return f"{self.id}.webp"

    @property
    def file(self) -> str:
        return f"{self.id}.petpack"


def read(data: bytes) -> list[Shared]:
    """Only ids made of plain letters are used, so every address stays inside our own folder. Raises ValueError."""
    try:
        d = json.loads(data)
        pets = d["pets"] if d["format"] == 1 else None
    except (KeyError, TypeError, RecursionError) as e:
        raise ValueError("not a list of pets") from e
    if not isinstance(pets, list):
        raise ValueError("not a list of pets")
    out = {}
    for n, p in enumerate(pets[:MOST]):
        if isinstance(p, dict) and isinstance(p.get("id"), str) and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,40}", p["id"]) and line(p.get("name"), 28):
            ink = p.get("ink") if p.get("ink") in labels.INK else "teal"
            shape = p.get("shape") if p.get("shape") in labels.SHAPES else labels.SHAPES[n % 4]
            out[p["id"]] = Shared(p["id"], line(p["name"], 28), line(p.get("by"), 40), ink, shape)
    return list(out.values())
