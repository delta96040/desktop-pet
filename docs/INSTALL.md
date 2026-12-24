# Installing AnyPets

AnyPets is free and open source. It isn't registered with Apple or Microsoft, which costs money, so both systems show a warning the first time you open it. The steps below show how to get past it. Only do this with a copy you got from someone you trust.

Get the newest version from the [download page](https://github.com/delta96040/desktop-pet/releases).

## Mac

Needs macOS 14 or newer, and an Apple chip (M1 or later).

1. Open the AnyPets .dmg file.
2. Drag AnyPets onto the Applications folder beside it.
3. Open AnyPets from Applications. Your Mac says it can't check the app. Click Done, not Move to Trash.
4. Open System Settings, then Privacy & Security, and scroll down to Security.
5. Beside "AnyPets was blocked", click Open Anyway, and confirm with your password or fingerprint.
6. Pick your first pet.

You only do steps 3 to 5 once for each version.

## Windows

Needs Windows 11, or Windows 10 version 1809 or newer.

1. Double-click the AnyPets Setup file.
2. If you see "Windows protected your PC", click More info, then Run anyway.
3. Click Install, then Finish. It never asks for an administrator password.
4. Pick your first pet.

If your PC blocks it with no Run anyway button, Smart App Control is on. Leave it on: it protects your PC, and it can't make an exception for one app.

## Can't see your pet?

- Pets hide while an app fills the whole screen. To change that, open Settings and turn off "Hide in full-screen apps and games".
- On a Mac, the cat's face is in the menu bar at the top. On Windows it's near the clock, perhaps behind the small arrow. Click it for the menu.
- The shortcut Option + Command + P (Ctrl + Alt + P on Windows) hides every pet and brings them back.

## Updating

Quit AnyPets, then install the new version over the old one. Your pets and settings stay.

## Removing it

First turn off "Open at login" or "Start with Windows" in Settings, and quit.

- Mac: drag AnyPets from Applications to the Trash.
- Windows: Settings, Apps, Installed apps, AnyPets, Uninstall.

Your own pets and settings are kept, in case you come back. To remove those too, delete this folder:

- Mac: Library/Application Support/AnyPets, in your home folder
- Windows: %LOCALAPPDATA%\AnyPets

## What it can see

- No permissions are needed. It counts key presses, to know when to settle down, and never reads which keys.
- It knows where windows are, never what's in them.
- It goes online only when you open Community, or press Connect in Twitch mode. Community sends no name or usage data. Twitch mode sends only the channel name you typed, and joins as a guest that can only read.

## The "pet" command, for people who use a terminal

A pet tells you when a long job is done: pet run -- make build

- Windows: tick the "pet" box while installing, then open a new terminal.
- Mac: run this line once, then open a new Terminal window:

    echo 'alias pet=/Applications/AnyPets.app/Contents/MacOS/pet' >> ~/.zshrc
