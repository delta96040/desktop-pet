# DESIGN: Matchbox

**Approved by the user on 23 December 2026.** Follow this for every screen. If something needs to change, discuss it with the user first, then update this file.

"Matchbox" is the name of the design. The app is called **AnyPets** (chosen 24 December 2026).

**The mockups are the reference.** Open them in a browser:
- `design/mockups/b3-cast.html`: library, community, import, find more pets, all 30 pets
- `design/mockups/b4-screens.html`: desktop, focus, personality, settings, first launch, errors. Light and dark, Mac and Windows

Where this file and a mockup disagree, this file wins.

## Direction

**Every pet lives in a printed matchbox.** Opening a box lets the pet out; an empty box means the pet is on the desktop. Playful, bold, something to collect.

The boxes and pets carry all the colour. Windows around them stay plain, so the app still feels at home on Mac and Windows.

**Signature details**
1. The box slides open and the pet climbs out.
2. The focus timer is a match that burns down.

## Colour

| Role | Light | Dark |
|---|---|---|
| Accent, match-head red | `#CF3A2B`, white text | same |
| Accent for links and small text | `#A32A1E` | `#FF9A89` |
| Window | `#FFFFFF` | `#222327` |
| Title bar | `#F4F4F6` | `#2B2C31` |
| Side panel behind a pet | `#DFE3E6` | `#2D3337` |
| Buttons, key caps | `#ECECF0` | `#3A3C43` |
| Lines, slider track | `#C9CBD2` | `#565963` |
| Switch, off | `#8B8E97` | `#70737D` |
| Text | `#1C1C20` | `#EDEDF0` |
| Second text | `#4D4F57` | `#ACAEB7` |
| Menu | `#FBFBFC` | `#2E3035` |

- **Red is the only accent.** It marks the main button, switched-on controls and the selected choice. One main button per window.
- **Printed things don't change in dark mode:** boxes, and the paper messages above a pet (`#FBF1DC` paper, `#23202B` ink).
- Box inks: teal `#2F6F73`, gold `#E9B93F`, sand `#F0DBA9`, red `#CF3A2B`, cream `#FBF1DC`, navy `#263A5E`, pink `#E88F84`. Full pairings and which pet uses which: `INK`, `INKS` and `SHAPE` in `b3-cast.html`.
- Normal text keeps at least 4.5:1 contrast in both modes. Colour is never the only signal: a finished build has a tick, a failed one a cross.

## Type

- **System font everywhere:** SF Pro on Mac, Segoe UI Variable on Windows. 14 for controls, 13 for hints, 17 semibold for message titles, 24 semibold for first launch, 64 medium for the focus clock.
- Fixed-width digits in anything that counts.
- **One heavy condensed face, on box labels and stamps only**, in capitals. The mockup uses Futura Condensed ExtraBold, a Mac font we can't ship. The app needs one free for both systems. First choice: League Gothic or Anton, both on Google Fonts under the Open Font License. **Check the licence, ask before downloading, and compare on real labels.**

## Shape and spacing

- 8-point grid; 4 for small gaps. Window padding 32 to 40.
- Corners are nearly square, like card: 3 for buttons and boxes. Windows, menus and switches follow the system.
- Boxes have a dark ink outline (2.5), a second printed line inside, and a striking strip at the bottom.
- Group with space, not with lines or cards.

## Pets

- **Toy look:** smooth 3D, big head, small body, soft light, glossy eyes. Never outlines or flat colour.
- Source: `design/mockups/pets3d.js`. The app plays images rendered from it and never draws 3D live.
- Feet touch the ground line. A pet standing on a window covers its edge by a pixel or two, with no gap.

## Screens

| Screen | What matters |
|---|---|
| **Pet on the desktop** | About 110 points tall at normal size. Messages are paper signs above it, one line long |
| **Pet menu** | Start 25 min focus; How lively (Still, Calm, Playful); Change pet; its settings; Send home. A real system menu |
| **Menu bar or taskbar icon** | Open your pets; Start 25 min focus; Hide all pets; Settings; Quit |
| **Pets** | Grid of boxes. Filters: All, Out now, Animals, Anime, Games, Stories, Famous. Search. Click a box to open it. Imported pets get a printed box too |
| **Community** | Pets shared on GitHub, with a Get button. Sharing asks who made the character |
| **Add a pet** | Drop a file, see it move, fix anything unclear, say who made it |
| **Find more pets** | Links to artists' own pages. No character names or pictures |
| **Focus** | 15, 25 or 50 minutes; clock; match; pet beside it |
| **Pet settings** | Energy, Curiosity, Chattiness, Clinginess, Mischief, Speed, Size; sounds; things it says; reset. The pet and a plain sentence change as you move a slider |
| **Settings** | "Stay quiet while I work" first, then reminders, then everyday options. A pet beside them shows the effect |
| **First launch** | Six boxes, left aligned. Then three tips beside the chosen pet |

## Main flows

1. **Bring out a pet:** open Pets, click a box, it slides open, the pet climbs out and drops onto the desktop.
2. **Add your own:** drop a file on "Add a pet", check it moving, choose who made it, press Add.
3. **Focus:** right-click a pet, "Start 25 min focus". It sits, the match burns above it, and it brings a drink at the end.

## Words

- Plain, short sentences. Buttons name the action: "Bring a pet out", "Not today".
- Problems say what happened, then what to do. Never blame the user, never say only "Error".
- No exclamation marks and no emoji.

| Situation | Text |
|---|---|
| No pets out | **Every pet is in its box.** Bring one out and it will drop onto your desktop. *Bring a pet out* |
| Incomplete file | **frog-pack.zip is incomplete.** The download probably stopped early. Download it again, then drop it here. Nothing else changed. *Choose a file* |
| Damaged pet | **Slime is missing 3 pictures.** It stays in its box until it's repaired. Your other pets are fine. *Repair, Not now* |
| Search finds nothing | No pet called "…" here. Try All, or look in Community. |
| Community can't load | **Can't reach the community.** Check your internet connection. Your own pets work as usual. *Try again* |

## Movement

- A box opens in 0.45 s and the pet follows just after. Other changes take under 0.2 s.
- Only pets move without being asked. No fades on scroll, no pulsing, no glow.
- **Where you put it down matters:** let go beside a side of the screen or a window and it holds on and climbs. Let go at the top and it hangs. Throw it at a side and it catches on. Let go anywhere else and it drops, then soon goes climbing by itself.
- **Two looks for our own pets** (agreed 24 December 2026): **Drawn**, flat colour with an ink outline, is what everyone starts with. **Toy**, soft and shiny, is a choice in Settings under "Your pets". Same pets, same moves. Pets that people add stay as their artist made them. Samples: `design/previews/looks.gif`.
- **Size:** one slider for every pet in Settings, from half to double. Each pet's own Size slider counts on top.
- **Copies:** "Duplicate" in a pet's menu makes another one hop out beside it, up to 20 pets. Copies share its settings and don't use up "Different pets out at once". "Keep only this one" sends the rest home, and so does clicking the box. Pets copying themselves is off at first, and stops at 8.
- **Ask it to** walk, climb, dance, sit or sleep, from its menu. It does so even at Still, or while you type.
- **Jump when I press a key:** off at first. One at a time, or all together. Only the number of key presses is known, never which.
- **Twitch mode** (agreed 24 December 2026): off until you press Connect, every time. Each viewer who chats gets a pet with a paper name tag, always the same pet for the same person. It joins chat as a guest that can only read. Viewers' names are never saved and their messages never shown. "Keep … away" in a viewer's pet's menu lasts until you disconnect. Pets added for home use only are never given to viewers. These pets don't count towards your own.
- **Mac widgets** on the desktop are walked on and climbed like windows. Rows of them make one path.
- **Reduce Motion on:** boxes open at once, the flame holds still, and pets stand and sit with no hops or bounces.

## Good behaviour

- Never takes keyboard focus, and clicks outside the visible pet always pass through.
- Sound and reminders start switched off. An alarm is the exception: you set it, so it gets through full-screen apps and the hide shortcut, brings a pet out if none is, and sounds for a minute unless you turn "Play a sound" off.
- Everything works from the keyboard, with a visible focus ring and names for screen readers.
- **Mac:** menu bar commands, ⌘, for Settings, ⌘W, ⌘Q. **Windows:** title on the left, Ctrl shortcuts, "Start with Windows".
- Hide every pet: ⌥⌘P on Mac, Ctrl+Alt+P on Windows. The user can change it.
- Windows can be resized. Smallest library size: 720 × 480.

## Never

Gradients behind content, frosted panels, rows of identical rounded cards, emoji as icons, centred hero layouts, made-up numbers, or empty cheerful copy.

## Still open

- **Name: settled.** AnyPets. The code keeps the internal name `petapp`.
- **App icon:** the tabby on a gold label with a red circle and a striking strip, from `art/icon.py`.
- **Label font**, as above.

## Website

Same Matchbox look; see [docs/SITE.md](docs/SITE.md).
