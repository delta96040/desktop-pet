# Build plan

For whoever builds this. Written 23 December 2026, after the design was approved.

**Read in this order:** this file, [SPEC.md](SPEC.md), [DESIGN.md](../DESIGN.md). Look things up in [RESEARCH.md](RESEARCH.md) (sections 9.2, 11, 12 and 14 matter most) and [CHARACTERS.md](CHARACTERS.md).

## What the user approved

- The design in `DESIGN.md`, and building **the whole first version in one continuous run**: milestones 0 to 7, with no stop for approval between them.
- Free and open source. MIT for the code, CC BY 4.0 for our pets.
- "Stay quiet" is a choice in Settings, not a rule.

## Ask the user first

- **Downloading anything**, with its name, source and size. The package list is below; get one clear yes, then install it all.
- **Creating the GitHub repository**, or pushing anything.
- Any package not on the list, any permission prompt, any other use of the internet.
- Writing outside this folder, apart from the app's own data folder. (Their go-ahead for `~/Applications` was about BAMA's Swift build scripts, not this app.)
- The app's final name, before milestone 7.

**Stop and offer choices** if risk test 1 or 2 fails, or if anything fails twice.

## Packages

| Package | Version checked | Size | Why |
|---|---|---|---|
| PySide6-Essentials (with shiboken6) | 6.12.1 | 117 MB | Windows, menus, drawing |
| pyobjc-core, -Cocoa, -Quartz (Mac only) | 13.1 | 1.4 MB | Window positions, front app |
| Pillow | 13.0.0 | 5 MB | Reading GIF, APNG, WebP and sheets |
| platformdirs | 4.16.0 | 0.1 MB | The right data folder on each system |
| pytest (tests only) | 9.2.0 | 0.4 MB | Tests |
| PyInstaller (packaging only) | 6.22.3 | 1.1 MB | Making the app |

All from PyPI. Use `uv` with Python 3.13, both already on this Mac, and a `.venv` inside this folder. Small helper packages come along with these. Play sounds with native calls, so the larger Qt Addons package isn't needed.

## Decided here, because the documents disagreed

- **Internet.** The spec said "none", but the approved Community screen needs it. Rule: **the app goes online only when the user opens Community**, to read a list of pets from our GitHub project. It sends no name, ID or usage data. "Share it" saves a `.petpack` and opens GitHub in the browser. "Find more pets" only opens the browser.
- **Until the GitHub repository is public,** Community says it isn't open yet, and "Share it" becomes "Save as a file". It is tested against a small web server on this computer. One real request was made: GitHub answers "not found" while the repository is private.
- **Repair** on a damaged pet restores it from the backup made at import. With no backup, it asks for the original file.
- **Brings a drink:** draw the cup as a separate small picture beside the pet.

## The art gap

**The pets have four poses: stand, walk, cheer, sleep. Living on windows needs more.** This is the largest hidden job.

| Clip | How |
|---|---|
| idle, walk, happy, sleep | Exist in `pets3d.js` as poses 0 to 3 |
| sit | New pose: like sleep, eyes open, head up |
| held | New pose: arms up, legs dangling. The app adds the swing |
| fall | New pose: arms out, eyes wide |
| land | Squash of idle |
| climb | New pose: seen from the side, hands and feet alternating |
| hang | New pose: arms straight up |
| tap | Idle with small hand taps, for typing |

- Add poses to the **shared pose function first**. It covers most characters at once. Then handle the ones with their own bodies: Slime, Mimic chest, Arcade ghost, Gertie, Ferris.
- **Bake once:** a script in `art/` renders every pet and clip to transparent sheets using headless Chrome, which is already on this Mac. Start with 256 × 256 at 12 frames a second, then measure size and memory. Walking left is walking right mirrored, unless something on the pet looks wrong that way.
- Colours set in the shader under an `if` with no other effect came out black on this Mac's graphics. Look at every pet after changing the shader.
- Look at every pet in every clip on a contact sheet before calling it done.

## Milestones

Working order is in SPEC.md. After each: it runs, the tests pass, look at it on screen in light and dark, compare with DESIGN.md, commit, and give the user a short plain summary.

| # | Extra notes |
|---|---|
| **0 Risk test** | In `spikes/`, thrown away later. Test the *packaged* app too. The Windows half needs the user's PC, so give them a download and a numbered checklist. Carry on with Mac work meanwhile, and say clearly that Windows is unproven |
| **1 One pet** | Bake the tabby with all clips first |
| **2 Windows as terrain** | Only edges that can be seen count. Test on two screens if there are two |
| **3 Quiet Engine** | Count key presses, never read them. Hotkeys: Carbon `RegisterEventHotKey` on Mac, `RegisterHotKey` on Windows; confirm neither needs a permission |
| **4 Useful** | Focus must survive sleep and restart, so save the planned end time, not a countdown |
| **5 Bring your own** | Make our own small test packs, including broken and hostile ones: huge images, file names that escape the folder, zip bombs. Never download an artist's pack |
| **6 The cast** | All 30 pets, all clips, personality, first launch, Community |
| **7 Ready for friends** | DMG, Windows installer, install guide |

## Risk test results, Mac, 23 December 2026

`spikes/check_mac.py`, 9 of 9 checks passed on the **packaged** app (macOS 27.2.1, one screen).

| Question | Result |
|---|---|
| Floats above windows without taking focus | Yes |
| Click on the pet reaches it; click beside it goes behind | Yes, using the fallback: click-through is switched as the pointer enters and leaves the visible pet, checked 20 times a second |
| Stays on a dragged window | Yes. Typical slip 5 points, worst 27, at up to 2,659 points a second |
| Processor use, one core | 0.6% standing, 3.4% walking, 5.3% on a moving window |
| Packaged size | 80 MB |

**Lessons for the real app**
- Check windows slowly at rest, and quickly from the moment a mouse button goes down. Without that, the pet lagged 58 points at the start of a drag.
- While walking, read the window list 10 times a second, not on every step.
- Keep the `NSWindow` settings in `float_on_top`.

**Not proven yet:** Windows; a second screen; several desktops (Spaces) and full-screen apps; a person clicking and dragging with a real mouse. The click check asked macOS which window would receive the click, and sent none.

## Progress

- **0 Risk test:** passed on Mac. The Windows version builds on GitHub, and starts and closes there. **A person still has to try it on a real PC** (`spikes/WINDOWS-TEST.md`).
- **1 One pet:** done on Mac. The tabby stands, walks, sits, sleeps, can be stroked, picked up and thrown, and remembers its place. 32 tests, plus `tests/live_mac.py` on the packaged app: 0.6% of one core when Calm, 3.5% when Playful. The menus so far hold only what works.
- **2 Windows as terrain:** done on Mac, and checked on GitHub's Windows computer (`tests/live_ride.py`: lands on a real window, rides it, falls when it closes). Pets walk along visible window tops, climb sides, jump up to 200 points to catch a window, hang from the bottom, and hop off. Up to three out: tabby, Shiba, ninja.
- **3 Quiet Engine:** done on Mac. 90 tests, and `tests/live_quiet.py` 6 of 6. Load from `tests/live_load.py`: 0.9% sitting, 4.5 to 4.8% walking. That is close to the 5% limit, so measure again after every milestone. `engine/quiet.py` decides everything; `platform/` only reports. "Stay quiet while I work" starts on, as in the approved mockup, and is in the menu bar menu until Settings exists.
- **4 Useful:** done on Mac. Focus sessions (saved end time, burning match, a drink at the break), four reminders, and the `pet` command (`pet run -- make build`, `pet say "text"`), which ships inside the app. 123 tests, plus `tests/live_command.py` on the packaged app.
- **5 Bring your own:** done on Mac. Shimeji packs (English and Japanese settings, or none), GIF, APNG, WebP, sprite sheets, folders of named pictures and single pictures. The Pets shelf, "Add a pet", repair, and `.petpack` files. 182 tests. `tests/run.sh` runs them side by side.
- **6 The cast:** done on Mac. All 30 pets with all ten moves (each looked at by eye), personality, sounds, things pets say, Settings, first launch, Community, Find more pets and credits. 227 tests. Packaged app: `tests/live_command.py` 5 of 5, `tests/live_quiet.py` 6 of 6, first launch opens Welcome. Load: about 1% sitting, 4.7 to 5.2% walking, the same as the commit before when measured in turns. 117 MB.
- Pet pictures now come from `art/pets3d.js`, not the mockup copy.

- **7 Ready for friends:** the app is called AnyPets. `packaging/make_dmg.sh` makes the Mac disk image (64 MB). `packaging/windows.iss` makes the Windows installer, for one person, with no administrator password, and `tests/live_install.py` installs, updates and removes it on GitHub's Windows computer. Install guide in `docs/INSTALL.md`, licences in `licences/`. 229 tests.
- **After 7:** pets hold on where you put them and use Mac widgets. Our pets come in two looks, Drawn (`resources/pets`, 64 pictures each) and Toy (`resources/toys`, 126 each), both made by `art/bake.py`. One size slider for every pet.
- **0.2.0, catching up with DPET:** copies, "Ask it to", jumping to keys (`tests/test_crowd.py`), alarms and reminder times (`features/alarms.py`, `ui/alarms_window.py`, `tests/test_alarms.py`), and `tests/live_crowd.py` for the real screen. A copy is called `shiba#2` in the code; `kind()` in `app.py` gives the pet it belongs to. 288 tests. Measured: 1 pet 4% of one core while lively, 20 pets 17 to 19% and 223 MB.
- **0.3.0, Twitch mode:** `features/stream.py` (reading lines, who has a pet), `ui/chat.py` (the connection), `stream.py` (viewers' pets), `ui/stream_window.py`. `tests/test_stream.py` uses a pretend Twitch, `tests/live_stream.py` the real one. 307 tests. Measured with ten viewers: 15% of one core, 213 MB.
- DPET's Workshop is our Community, which can't work until the repository is public.

**Making a release:** change the version in `src/petapp/__init__.py` and `pyproject.toml`, run `uv lock`, then `packaging/make_dmg.sh` and the Windows workflow. Never change the bundle identifier or the installer's AppId, or updates and "Open at login" break.

**Lessons**
- Pets and settings live outside the app, in `AnyPets` in the system's own data folder. A folder from before the name (`petapp`) is moved there once.
- Reading the window list costs about 2 ms on this Mac. Don't look at all for pets sitting or walking on the floor; every 0.5 s for one off to climb, 0.2 s on a window, 0.1 s in the air, 8 ms while a window moves.
- Full screen on Mac: `currentSystemPresentationOptions` says nothing about other apps, so `full_screen()` reads the space type through SkyLight, a private, read-only call. If it's missing, a simpler check takes over, which can't tell full screen from an enlarged window with a hidden Dock. A Mac App Store version couldn't use it.
- Windows has no plain key count. "Input happened and the mouse stayed still" counts as typing. Scrolling can look like typing.
- ⌥⌘P is also Finder's shortcut for its path bar. Ours wins while the app runs. It can be changed in Settings, and needs at least two modifier keys.
- Live tests use small windows that say they close by themselves, and photograph only our own windows. The user works in full-screen apps and closes anything in the way.

- **The end of a focus session shows even over a full-screen app**, because the user asked for it. Results from `pet run` wait, since the full-screen app may be a presentation.
- `pet run` shows only the program and its first plain word. The rest of a command may hold passwords.
- Load changes with the Mac's processor speed: walking measured 4.1 to 6.0% on the same day. Compare two versions side by side, never one reading against an old one.
- Reminders are in the menu bar menu and in Settings. "Focus timer" in the menu opens the Focus window; clicking the match sign does too.
- `tests/draw_screens.py` draws every window in light and dark without showing it.

- **Imports never touch the disk by a name from the file.** Zips are read in memory with limits, pictures go through five known readers only, settings with a document type are refused, and formulas in Shimeji settings are never worked out. Packs we open are drawn again and rewritten from what we understood.
- The standard Shimeji poses, anchors and timings come from the real `actions.xml` of shimeji-ee. **The Japanese names are from memory and unchecked,** and no real artist's pack has been tried, because we don't download them. The user's own packs are the real test.
- Shimeji pictures face left, ours face right, so they are mirrored. "Turn it around" fixes a pet that walks backwards.
- Labels use a font each system already has (Futura Condensed on Mac, Impact on Windows) until the shared one is chosen.
- `tests/draw_shelf.py` draws the Pets and Add windows. Lay windows out with `WA_DontShowOnScreen`; a bare `grab()` hides layout mistakes.

- **Pets climb the sides of the screen too** (24 December). The user said the pets didn't climb. Replaying an hour against their real desktop gave 0 climbs: one app filled the screen, and only window sides could be climbed. Every test had a small window in it, so none noticed. Now about 60 climbs an hour on Calm and 165 on Playful, on that same desktop. Test new behaviour with one app filling the screen, not only with a tidy scene.
- **Opening the app must always show something.** With a settings file from the first version and no pet out, it opened with nothing on screen. Now: Welcome, or the Pets window. When an app fills the screen, Welcome and Pets say that the new pet is hiding, and Welcome offers "Show it anyway".
- A pet that is brought out shows its moves first: cheer, climb, hang, sit, walk. `tests/live_moves.py` watches this on the real screen.
- Personality sliders only act inside the chosen level (Still, Calm, Playful); 50 changes nothing. `engine/nature.py` holds all the sums.
- In Community, only ids made of small letters, digits and dashes are used, so every address stays inside our own folder. Files have size limits, and pets pass the same checks as any opened file.
- `tests/draw_settings.py` draws the windows from milestone 6 in light and dark.
- `tests/live_load.py` prints "interrupted" when the pet picks something else to do. A pet that falls during a reading spoils it (6.4% instead of 1%), so repeat an odd number before believing it.

**Not proven yet:** a person dragging, throwing and pressing the shortcut; a second screen; the Windows app on a real PC; "Open at login" switched on for real; sounds heard by a person; getting a pet from the real Community; double-clicking a `.petpack` file.

## Rules for the code

- `engine/` has no Qt and no system code, so it can be tested without a screen.
- Only `platform/` touches pyobjc or Win32. Only `paths.py` knows where files live.
- Packs are data. Never run anything found inside one.
- Save files carry a version number, are written to a temporary file and swapped in, and keep one backup.
- Small files, clear names, no clever tricks.

## What is known, and what isn't

- **Tested on this Mac:** window positions, the front app and a key-press count can be read with no permission.
- **Not tested:** anything on Windows; Qt's click-through; speed of the pet in Python; importing a real Shimeji pack.
- The mockups were tested by script in Chrome: 27 checks on round 3 and 38 on round 4. That says nothing about the app.
