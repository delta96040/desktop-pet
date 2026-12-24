# AnyPets

Desktop pets for Mac and Windows. They walk along your windows, climb the sides of the screen, hang from the top, and keep quiet while you work.

- 30 pets to start with, none of them locked.
- Bring your own: Shimeji packs, GIF, APNG, WebP, sprite sheets, or a single picture.
- Duplicate any pet, ask it to walk, climb, dance, sit or sleep, and let pets jump as you type.
- Twitch mode: everyone who chats on your stream gets a pet with their name on it. It only reads chat, and needs no Twitch login.
- A focus timer, alarms, gentle reminders as often as you like, and a `pet` command that tells you when a long job is done.
- Free, open source, no account, no tracking.

**[Download](https://github.com/delta96040/desktop-pet/releases)** · [How to install](docs/INSTALL.md) · [Share a pet](community/README.md)

## For developers

Python 3.13, PySide6. With [uv](https://docs.astral.sh/uv/):

    uv sync
    uv run python -m petapp          (with PYTHONPATH=src)
    tests/run.sh
    packaging/make_dmg.sh            (Mac disk image)

The Windows installer is made by `.github/workflows/windows-app.yml`. Start with [docs/BUILD.md](docs/BUILD.md).

## Licence

Code: [MIT](LICENSE). Our pets, sounds and icon: CC BY 4.0. Parts we use: [licences](licences/READ-ME-FIRST.txt). Pets that you import keep their own artists' terms.
