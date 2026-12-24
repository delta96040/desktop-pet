# MVP spec

23 December 2026. **Status: approved, ready to build.** Build notes: [BUILD.md](BUILD.md). Design: [DESIGN.md](../DESIGN.md). Background: [RESEARCH.md](RESEARCH.md), [CHARACTERS.md](CHARACTERS.md).

## What we're building

A desktop pet for Mac and Windows. Pets walk on your real windows, you can bring any character you like, and they can stay out of the way while you work, if you want them to.

**MVP promise:** *my own pet, on my own windows, as lively or as quiet as I like.*

**For:** people who like having a character around while they work, study or code.

## Decisions

| Topic | Decision | Status |
|---|---|---|
| Platforms | Mac and Windows, equal from the first milestone | Decided |
| Art | Free or AI-assisted, with a human edit | Decided |
| Price | Free and open source. MIT for code, CC BY 4.0 for our pets | Decided |
| Sharing | People can share pets they made. It lives in a free GitHub gallery. Steam Workshop is a later option ($100 per app) | Decided |
| Toolkit | Python 3.13 and PySide6 | Follows from the price decision |
| First 30 pets | As listed in CHARACTERS.md | **Assumed**, no swaps requested |
| Systems | macOS 14+ on Apple silicon, Windows 11 | **Assumed** |
| Release | Friends first, public with V2 | **Assumed** |
| Privacy | No accounts, no tracking. Goes online only when the user opens Community, to read the list of pets from GitHub | Follows from the approved Community screen |
| Language | English | **Assumed** |
| Name | AnyPets | Chosen 24 December 2026 |

---

## Screens

| # | Screen | What it does |
|---|---|---|
| 1 | **The pet** | A small see-through window on the desktop. Click to pet it, drag to pick it up, flick to throw |
| 2 | **Bubble** | One short line or sign above the pet, for timers and alerts |
| 3 | **Pet menu** (right-click the pet) | Start focus, presence level, change pet, settings for this pet, send home |
| 4 | **Menu bar / tray icon** | The same essentials, plus "Hide all pets" and Quit. Works even when no pet is visible |
| 5 | **Pet library** | All pets, built-in and yours. Search, preview, add to desktop, export, delete your own |
| 6 | **Import wizard** | Drop a file, preview it moving, fix anything unclear, answer who made it, done |
| 7 | **Pet settings** | Five personality sliders, size, speed, sounds, speech lines, reset |
| 8 | **App settings** | "Stay quiet" switch and its rules, hidden-in-these-apps list, nudges, hotkey, start at login, credits |
| 9 | **First launch** | Choose one pet, see it drop in, three short tips. Under a minute |

**When things are empty or go wrong**
- No pets on the desktop: the library shows one button, "Bring a pet out".
- An import fails: say which file and why, in plain words. The desktop is unaffected.
- A pet's files are damaged: it is skipped with a note in the library. The app still opens.

---

## User stories

**Living on the desktop**
1. *As a user, I want my pet to walk on my windows.* It uses only edges I can see, rides a window I drag, and falls when that window closes.
2. *I want to pick it up and throw it.* It swings while held, flies in the direction I flick, and lands. Beside a side or the top of the screen it holds on.
3. *I want to click things behind it.* Clicks outside the visible pet always reach what's underneath.
4. *I want it on any monitor.* Its size stays right on screens with different scaling, and unplugging one brings it back safely.
5. *I want up to three pets out at once.* The limit can be raised in settings.

**Staying quiet (optional)**

One switch in Settings, **Stay quiet while I work**, controls stories 6 and 8. Each rule under it can also be turned off alone. With it off, pets stay lively everywhere. Hiding with the hotkey and never stealing keyboard focus always apply.

6. *I want it gone in full-screen apps, games and presentations.* It hides within a second and returns afterwards.
7. *I want one hotkey to hide everything.* It works from any app.
8. *I want it to react to my typing, then settle.* It taps along at first, and after two minutes of steady typing it sits down. No key I press is ever read or stored.
9. *I want it to notice when I'm away.* It sleeps after 10 minutes and greets me once when I return.

**Being useful**

10. *I want focus sessions.* I choose a length, the pet settles beside me, and it brings a drink at the break. Sleep or restart doesn't break the timer.
11. *I want gentle nudges.* Water, posture, eyes and stretch, all off at first, based on active time, two an hour at most.
12. *I want to know when a command finishes.* `pet run -- <command>` makes the pet bring a tick or a cross. `pet say "text"` shows a message from any script.

**Making it mine**

13. *I want to import a Shimeji pack.* Folder or zip. Standard packs work without questions, and I get a short report.
14. *I want to use a GIF, APNG, WebP or sprite sheet.* I see a live preview and label what each animation is.
15. *I want to turn one picture into a pet.* It breathes, hops and lands with no animation work from me.
16. *I want to change its personality.* Sliders act at once, and Reset always restores the original.
17. *I want to share a pet.* Export makes one `.petpack` file; double-clicking it opens a preview. Export is off for someone else's character.

**Trust**

18. *I want it to be light.* Under 1% of one core at rest, under 5% with one pet walking.
19. *I want no scary permission prompts.* The MVP asks for none.
20. *I want my pets to be safe.* Updating the app never changes or deletes anything I made.

---

## Data model

All stored as plain files on the user's computer.

| Item | Holds |
|---|---|
| **Pet** | id (`builtin:shiba`, `user:…`), name, style, format version, clips, default personality, speech lines, sounds, credit |
| **Clip** | name (idle, walk, sit…), frames, time per frame, movement, ground point, loops or not |
| **Credit** | artist, licence, source link, how it was made, owner type: *mine*, *free to share*, *someone else's* |
| **Pet changes** | pet id, changed sliders, size, speed, speech lines. Kept apart from the pet, so Reset is easy |
| **Pet on desktop** | pet id, screen, position |
| **Focus session** | start, planned end, finished or stopped early |
| **Nudge** | kind, on or off, active minutes between, paused until |
| **Settings** | presence level, hidden-in apps, hotkey, sound, start at login |

The front app, typing count and window positions are used live and **never saved**.

---

## Milestones

**Built in one continuous run**, with no stop for approval between milestones. They stay as the working order, and each must compile, run and pass its tests on the Mac before the next. The one planned stop is a failed risk test.

| # | Milestone | Done when |
|---|---|---|
| **0** | **Risk test** (throwaway) | A pet floats on top, clicks pass through, it rides a dragged window, CPU is acceptable, and all of it works as a packaged app. **If floating or click-through fails, we stop and choose the fallback together** |
| **1** | **One living pet** | Stories 2 and 3 with the tabby, which also walks, sits and sleeps. Tray icon, quit, saved position |
| **2** | **Windows as terrain** | Stories 1, 4 and 5 |
| **3** | **Quiet Engine** | Stories 6 to 9, with CPU measured against story 18 |
| **4** | **Useful** | Stories 10 to 12 |
| **5** | **Bring your own** | Stories 13 to 15 and 17, library and import wizard |
| **6** | **The cast** | Body families for the six originals, all 30 pets, personality sliders (story 16), first launch |
| **7** | **Ready for friends** | Mac DMG and Windows installer, tested on clean accounts, with a one-page install guide. Stories 19 and 20 confirmed |

**Testing on your Windows PC.** I can't reach that computer from here, so I need you for two short checks: the risk test at the start and the full app at the end. I'll give you one download and a numbered checklist each time. Windows bugs found at the end get fixed then. The simplest way to build Windows versions is a private GitHub repository; I'll ask before creating one.

---

## Not in the MVP

AI chat, the mix-and-match creator, behaviour sets, pets playing together, furniture, badges, drop zone, notes, weather, music, streaming, plugins, automatic updates. They're all in the [roadmap](RESEARCH.md#13-roadmap).

## After approval

Done: the design was approved on 23 December 2026 and saved as DESIGN.md. Building follows [BUILD.md](BUILD.md).
