# Design options

23 December 2026. **Status: B, Matchbox, approved.** The final design is in [DESIGN.md](../DESIGN.md); this file is the history. Round 1's flat pets were placeholders. Round 2 (`mockups/b2-matchbox-3d.html`) has 3D pets.

Open the files in `mockups/` by double-clicking them. They work in any browser, and most things are clickable.

| | A. Ledge | B. Matchbox | C. Light table |
|---|---|---|---|
| **Mood** | Barely there, light, quick | Playful, bold, something to collect | Focused, capable, hands-on |
| **Idea** | The pets are the interface; the app is just the ledge they stand on | Every pet lives in a printed box. Empty box, pet is out | Every pet is a strip of frames you can reach into |
| **Feels like** | The Dock, Dropover, Yoink | Delicious Library, a shelf of real objects | Final Cut Pro, Aseprite |
| **Accent** | Tennis-ball yellow | Match-head red | Animator's pencil blue |
| **Type** | System font only | System font, plus one heavy condensed face on labels | System font, monospace for frame numbers |
| **Layout** | Strip along the bottom of the screen | One window, a grid of boxes | One window, four panels |
| **Signature** | Pets wait at real size, already moving, and jump out | The box slides open and the pet climbs out | Neighbouring frames glow through in blue |
| **Trade-off** | Lovely with 12 pets, a long scroll with 100 | Every pet needs a label, though the app can print them itself | Powerful, but feels like work to someone who just wants a cat |

## Wireframes

```
A. LEDGE                      B. MATCHBOX                  C. LIGHT TABLE
┌──────────────────────┐      ┌──────────────────────┐     ┌────┬───────────┬─────┐
│  your windows        │      │ All  Out now   [find]│     │pets│           │ who │
│        pet           │      │      ▭               │     │ ●  │   PET     │ it  │
│   ┌────▔▔───┐        │      │ ┌──┐┌──┐┌──┐┌──┐┌──┐ │     │ ●  │  + ghost  │ is  │
│   │         │        │      │ │1 ││2 ││3 ││4 ││5 │ │     │ ●  │  frames   │     │
├──────────────────────┤      │ └──┘└──┘└──┘└──┘└──┘ │     │ ●  ├───────────┤ what│
│ All Animals   [+ add]│      │ ┌──┐┌──┐┌──┐┌──┐┌ ─┐ │     │ ●  │▢▢▢▢ idle  │ it  │
│ pet  pet  pet  pet   │      │ │6 ││7 ││8 ││9 ││ +│ │     │    │▢▢▢▢ walk  │ does│
│ ━━━━━━━━━━━━━━━━━━━━ │      │ └──┘└──┘└──┘└──┘└ ─┘ │     │    │▢▢   fall  │     │
└──────────────────────┘      └──────────────────────┘     └────┴───────────┴─────┘
```

## How it works, in every direction

- **Getting around:** right-click a pet for everything about that pet. The menu bar or tray icon does everything else, and works when no pet is visible.
- **First launch:** you see the pets, pick one, and it drops onto your desktop. No account and no permission prompts. Three short tips, then it leaves you alone.
- **Nothing here yet:** the empty space tells you what to drop into it.
- **Stay quiet:** one switch at the top of Settings, with its rules beneath. A pet beside it shows the difference at once.

**Main flows**
1. *Bring out a pet:* open the pets, click one, it climbs or jumps onto your desktop.
2. *Add your own:* drop a file, check it moving, say who made it, done.
3. *Start focus:* right-click a pet, "Start 25 min focus". It settles, then brings a drink at the end.

## Recommendation: B, Matchbox

- **It can't be mistaken for another app.** A and C are good versions of familiar things.
- **It explains sharing without words.** A `.petpack` file *is* a box. "Home use" stamped on the label shows why someone else's character can't be exported.
- **It suits variety.** Anime, cartoons, dinosaurs and a coffee mug look like one collection because the label ties them together. It also scales to 100 or more pets.
- **Your own pets get the same treatment.** An imported picture gets a printed label like the rest.

**Worth borrowing:** C's frame strips would make a good "edit animations" view inside B later.

**To settle if B is chosen:** the label typeface in the mockup is a Mac font used as a stand-in. The app needs one we're licensed to ship on Windows too. Dark mode is drawn in round 4.

## Round 4: the remaining screens

23 December 2026. `mockups/b4-screens.html`, with switches for light and dark, Mac and Windows. **Approved.**

- **Focus timer:** a match burns down as the session passes. The same small match sits above the pet on the desktop.
- **Dark mode:** windows go dark; the printed boxes and paper messages keep their colours.
- **Pet menu:** focus, three liveliness levels, change pet, settings, send home.
- **Settings:** "Stay quiet while I work" is first, with its rules beneath. Reminders start switched off.
- **First launch:** pick one of six boxes, see the pet, read three tips.
- **Problems:** each message says what happened and what to do next.
