# Desktop pet engine: research and roadmap

23 December 2026. Working title only. No application code has been written.

**How to read the claims.** **[T]** means tested on this Mac today (macOS 27.2.1, Apple silicon). **[S]** means it comes from a source listed at the end. Anything unmarked is engineering judgement and should be proven in the first milestone.

**Difficulty.** *Easy*: well-trodden. *Moderate*: works, with platform differences. *Hard*: real risk, or needs a server.

**Terms used below**
- **GPL / LGPL:** open-source licences. GPL requires your whole app to be open source when you share it; LGPL does not.
- **Gatekeeper / SmartScreen:** the Mac and Windows checks that warn about apps from unknown developers.
- **Code signing:** a digital stamp proving who made an app. **Notarising** is Apple's extra malware scan. An **EV certificate** is the expensive Windows version of the stamp.
- **MSIX:** the package format used by the Microsoft Store.
- **Clip:** one short animation, such as "walk".

---

## 1. The short version

**The idea worth building:** *bring any pet you like, and it behaves itself.* Rivals are strong on characters or on charm. None I looked at combines free importing, real use of every window on screen, and good manners during work.

**Three bets that make it distinct**

1. **Anything becomes a pet.** A Shimeji folder, a GIF, a sprite sheet, or one single picture.
2. **Every window is terrain, with no permission prompt.** Shimeji-style apps follow only the active window. We can use all of them.
3. **The pet is how your computer taps you on the shoulder.** It walks over when a build finishes or a coding agent needs an answer, and otherwise stays out of the way.

**Four findings that change the original plan**

| Finding | What it means |
|---|---|
| PyQt6 is GPL-3.0 only, unless you buy a commercial licence. PySide6 is available under the LGPL. **[S]** | Use **PySide6**. The code is nearly identical, and it leaves us free to choose a permissive licence such as MIT, which Steam also prefers. |
| Shijima-Qt, the closest existing app (Qt 6, Shimeji import, Mac/Windows/Linux), was archived. Its author wrote that Qt "was not the right framework" and blamed the number of hacks. **[S]** | Some of that pain was Linux, which we skip. Still, prove the overlay in a short test before building anything on it (section 11). |
| A Mac app with **no permissions at all** can read the position of every window, which app is in front, and a running count of key presses. **[T]** | Walking on windows needs no Accessibility prompt. Many similar apps ask for one. |
| Paying for an EV certificate no longer skips the Windows SmartScreen warning. Apps from the Microsoft Store as MSIX show no warning, and individual registration is now free. **[S]** | For public Windows release, the Store is the cheapest clean route. |

---

## 2. What exists today

| App | Does well | Gap we can fill |
|---|---|---|
| **Desktop Mate** (free, Windows and Mac) | Polished 3D characters that sit on windows | 50 paid DLC items on its Steam page; English reviews "Mixed", 61% of 5,472. Its developer has said custom VRM models don't suit his vision. **[S]** |
| **VPet-Simulator** (free, open source) | 200+ animations, Workshop, code plugins; 95% of 3,780 English reviews positive | Windows only. Its built-in art has its own licence, so we can't reuse it freely. **[S]** |
| **Bongo Cat** (free, Windows and Mac) | One tiny reaction to typing, plus random hats; peaked around 194,000 players at once | No custom pets. Proves that a small reaction beats a long feature list. **[S]** |
| **Shimeji-ee** and forks | Huge library of community characters | Needs Java. Setup means folders and hand-edited XML. **[S]** |
| **DPET** | Shimeji-format Workshop, water reminder, alarms | Free on Steam. Users upload Shimeji-format pets to its Workshop; many are fan-made packs by outside artists. |
| **Desktop Pet Engine** (Oli Studio, due Q4 2026) | Behaviour-tree editor, Workshop | Direct future rival. Only Windows requirements listed. **[S]** |

**Openings:** free importing on *both* Mac and Windows, no locked characters, no setup, and real usefulness. Each exists somewhere; I found no app with all four.

---

## 3. The foundation: the Quiet Engine

*Update, 23 December: this is an option in Settings. When it is off, pets stay lively everywhere.*

Every feature below passes through one gate, so no feature decides by itself to interrupt. This is the most important design decision in the document.

**Four presence levels**

| Level | Pet behaviour | Switches on when |
|---|---|---|
| **Hidden** | Gone | Full-screen app, game, presentation, chosen apps, or a hotkey |
| **Still** | Sits at a screen edge, no wandering, no bubbles | Focus session, steady typing, or a call |
| **Calm** (default) | Short walks, long rests, silent | Normal use |
| **Playful** | Runs, plays, chases | You choose it, or you start playing with the pet |

**An interruption budget.** Three kinds of message, and nothing else:

- **Asked for** (your timer, your build): always delivered.
- **Helpful** (a stretch nudge): waits for a natural pause, two an hour at most, one-click "not today".
- **Just for fun** (chatter): never while you type, and never makes a sound by default.

**Fixed rules**

- Never takes keyboard focus. Never covers the text cursor or the pointer.
- Clicks pass through everything except the visible pet.
- Sound is off until you turn it on.
- One hotkey hides everything at once. Quitting is always one click away.
- No screen time spent moving means almost no CPU. Targets: under 1% of one core at rest, under 5% with one pet walking. These are goals to measure, not results. RunCat, a menu bar pet, drew criticism for keeping Macs out of their energy-saving states. **[S]**

Below, each **Guardrail** line lists only what a feature needs *beyond* these rules.

---

## 4. All-access roster and in-app pet creator

### How the pipeline works

One internal format, many doors in. The engine never sees a Shimeji file or a GIF, only a finished pet.

```
Shimeji folder ─┐
Sprite sheet ───┤                 ┌ frames packed into a sheet (PNG)
GIF/APNG/WebP ──┼─► importer ─►   ├ clips (idle, walk, climb…)      ─► engine
One picture ────┤   + preview     ├ behaviour (plain data, no code)
Mix-and-match ──┘                 └ credits and licence
```

- **Clips, in three tiers.** *Required:* idle. *Standard:* walk, sit, sleep, fall, land, dragged, climb, hang, happy. *Extra:* eat, dance, wave, work, alert.
- **Missing clips are filled in, never an error.** No climb clip? Rotate the walk. No sleep clip? Slow the idle down and add a "z". This is what lets one picture be a full pet.
- **Memory is the real limit.** A 256×256 frame uses about 0.26 MB once decoded, so a 46-image Shimeji set needs about 12 MB. Ten copies of one pet must share the same images.

### 4.1 Built-in cast, all unlocked
- **What and why:** Animals, anime, cartoons, games, legends, objects and more, all available on first launch with no store screen. **30 pets in the MVP, about 40 in V2, 100 or more in V3.** The full list is in [CHARACTERS.md](CHARACTERS.md).
- **Feasibility:** *Easy* in code, *hard* in art. Start with free, already-animated characters, then make originals by animating **seven body families** once and changing the skin. Only characters whose terms allow it can ship, so names like Pikachu or Naruto come in through the user's own import.
- **Guardrail:** First launch shows one pet, chosen by you. Never a crowd.

### 4.2 Any-picture pet
- **What and why:** Drop in one picture of your cat, a doodle or a logo. It breathes, hops, tilts and squashes on landing. The fastest route from curious to attached, and I found no rival that leads with it.
- **Feasibility:** *Easy* for the movement (it is just scaling and rotation) and for pictures with transparent backgrounds. *Moderate* for background removal: ship a simple colour-key eraser first, since AI removers add a large download.
- **Guardrail:** Everything stays on the computer. No upload.

### 4.3 Import wizard
- **What and why:** Drop anything on the window. It detects the type, shows the pet moving, and asks only what it can't work out.
  - **Shimeji folder or zip:** recognised by its image names and `conf` folder.
  - **Sprite sheet:** suggests a grid, you adjust it, then label each row.
  - **GIF, APNG, WebP:** each file becomes one clip; "What is it doing here?" with picture buttons.
- **Feasibility:** *Moderate*. Pillow reads all these formats on both systems; convert everything to PNG sheets on import, because Qt's own support is uneven. Set limits on image size, frame count and unzipped size, and refuse files that try to write outside the pet's folder.
- **Guardrail:** Imports are copies. The original files are never changed. The wizard asks who made the character; someone else's character stays on that computer, with Export off.

### 4.4 Mix-and-match creator
- **What and why:** Choose body, head, ears, outfit and accessory, then recolour. Players love dressing-up systems, and every result is a shareable pet.
- **Feasibility:** *Hard*, mostly in art. Parts need matching anchor points on every frame of every clip. Our own pets are made with the same seven body families, so **the core is built in the MVP and opened to users in V2**, one family first. Recolouring is easy if art uses named colour slots (fur, belly, accent) instead of fixed colours. Accessories on *imported* pets can only follow a head point that the user marks, so expect a looser fit.
- **Guardrail:** A "surprise me" button and good defaults, so a nice pet takes under a minute.

### 4.5 Personality without code
- **What and why:** Five sliders (energy, curiosity, chattiness, clinginess, mischief), plus a list of cards that read like sentences: "**When** I start typing **→** sit down **→** sometimes yawn." Also speech lines, sounds, size, speed and gravity. Works on every pet, built-in or imported.
- **Behaviour sets:** ready-made acting styles, such as Crew, Gadget helper, Power-up and Shape-shifter, that work on any pet. See [CHARACTERS.md](CHARACTERS.md).
- **Feasibility:** *Easy to moderate*. Sliders just change how likely each behaviour is. Your changes are saved as a layer on top of the pet, so "reset" always works and updates don't erase them.
- **Guardrail:** Sliders change liveliness *within* the current presence level. A hyper pet still sits during focus.

---

## 5. AI and context-aware features

**Privacy promise to print in the app:** *we look at which app is in front and how fast you type, never what you type or what is on screen. Nothing leaves your computer unless you turn on online chat.*

### 5.1 Knows what kind of work you're doing
- **What and why:** Puts on glasses when your code editor is in front, grabs popcorn for video, settles down for a call. It feels noticed rather than watched.
- **Feasibility:** *Easy*. The front app is readable without permission on Mac **[T]** and with standard Win32 calls on Windows. An editable list maps apps to moods. Telling *websites* apart needs window titles or browser access, which means a permission on Mac: leave it out.
- **Guardrail:** It shows by costume or pose, never by comment. No "I see you're on YouTube again."

### 5.2 Typing rhythm
- **What and why:** Taps along as you type and cheers quietly after a long burst. Bongo Cat's success rests on this one effect.
- **Feasibility:** *Easy on Mac*: the system exposes a plain count of key presses, readable with no permission **[T]**, so the app never sees which keys. *Moderate on Windows*: "last input time" is easy but mixes keys and mouse. Avoid keyboard hooks, which security software may treat as a keylogger.
- **Guardrail:** Movement stays inside the pet's own outline. After two minutes of steady typing it settles into Still.

### 5.3 Notices when you leave and return
- **What and why:** Falls asleep when you step away; wakes and stretches when you're back, holding anything that finished meanwhile ("Export done, 12 minutes ago").
- **Feasibility:** *Easy* on both. Idle time needs no permission **[T on Mac]**.
- **Guardrail:** One greeting per return, and only after 10 minutes or more away.

### 5.4 Clipboard and screenshot helper, on request
- **What and why:** Drop text or a screenshot on the pet for quick actions: strip formatting, count words, resize, copy the text out of a picture.
- **Feasibility:** *Moderate*. Do **not** watch the clipboard: Apple has announced prompts for apps that read it unasked **[S]**, and people dislike it. Text recognition is built into both systems, but reaching it from Python takes platform code.
- **Guardrail:** Acts only on what you hand to it.

### 5.5 Optional chat with a brain you choose
- **What and why:** Short in-character replies, a rubber duck for debugging, a sentence of encouragement built from your real day.
- **Feasibility:** *Moderate*. One small interface with several backends, all off by default:

| Backend | Cost | Catch |
|---|---|---|
| Written lines (default) | Free | Not a conversation, but good writing carries it far |
| Apple's on-device model | Free, private | Mac only, needs Apple Intelligence. macOS 27 includes an `fm` command **[T]**, but an administrator must accept its terms once. Apple's Python kit is in beta. **[S]** |
| A local model server the user already runs | Free, private | Several GB of memory. Never bundle a model |
| Online API with the user's own key | Very low | Needs internet and consent. Example: Claude Haiku 5.5 at $0.10 per million tokens in and $0.50 out **[S]**. At 1,500 in and 100 out per message, 1,500 messages a month cost roughly $0.30, more if the model uses extra thinking |

  Store keys in the Mac Keychain or Windows Credential Manager. Never ship your own key inside the app: it will be extracted.
- **Guardrail:** The pet never starts an AI conversation. Replies are at most two sentences, with a clear mark when text was sent online.

---

## 6. Productivity and developer/creator tools

### 6.1 Shoulder tap (the standout feature)
- **What and why:** Type `pet run -- make build` and go read something. The pet strolls over with a tick or a cross when it ends. It also works for renders, uploads, test runs and **coding agents waiting for your answer**. A notification is easy to miss; a small creature holding a sign is not.
- **Feasibility:** *Easy to moderate*. A small companion command sends a message to the running app through a local channel (`QLocalServer`: a named pipe on Windows, a Unix socket on Mac), so there is no open network port and no firewall prompt. Watching a folder for a finished export is a simple second route.
- **Guardrail:** Waits at the screen edge until you look over. Failure looks concerned, never alarming. Several results are merged into one visit.

### 6.2 Focus companion
- **What and why:** The pet *does the session with you*: reads or naps while you work, then brings a drink to announce the break. A Pomodoro timer you'd miss if it were gone.
- **Feasibility:** *Easy*. Save the end time rather than counting down, so sleep and restarts don't break it.
- **Guardrail:** The timer is hidden by default; hover to see it. Ending early has no penalty.

### 6.3 Care nudges
- **What and why:** Water, posture, eyes, stretch. The pet does the thing itself (drinks, stretches, looks away), which is a gentler cue than a message.
- **Feasibility:** *Easy*. Based on active time, not the clock, so a break you already took counts.
- **Guardrail:** Off until chosen. Ignored twice means it backs off for the day.

### 6.4 Drop zone
- **What and why:** Drop files on the pet; it chews and hands back the result: smaller images, converted format, a zip, a merged PDF.
- **Feasibility:** *Easy* for images, zip and PDF with Pillow and pypdf. *Moderate* for video: ffmpeg adds size and licence duties, so use a copy the user has installed, or wait.
- **Guardrail:** Always writes a new file beside the original. Appears as a target only while you're dragging something.

### 6.5 Pocket: notes and launcher
- **What and why:** The pet carries sticky notes and a few favourite apps, folders and links. A reminder is a note it brings back at the right time.
- **Feasibility:** *Easy*. A global hotkey is *moderate*, as each system needs its own code.
- **Guardrail:** Opens only by click or hotkey, and closes as soon as you click away.

### 6.6 Music reactions
- **What and why:** Headphones and a gentle bob when music plays.
- **Feasibility:** *Moderate on Windows*, which has an official media API. *Awkward on Mac*: Apple closed general access to now-playing data in macOS 15.4 **[S]**. The clean route is asking Music and Spotify directly, with one permission prompt for each. Real beat-matching means capturing system audio, which needs a further Mac permission: leave it for later.
- **Guardrail:** Small bobbing only. Stops during calls and focus.

---

## 7. Physics, surroundings and multiple pets

### 7.1 Every window is terrain
- **What and why:** Pets walk along title bars, climb sides, hang from edges, ride a window you drag and tumble when you close it. This is the moment people show their friends.
- **Feasibility:** *Moderate*, and the core technical risk.
  - **Mac:** one call returned bounds, stacking order and owner for every window with **no permission** **[T]**. It took about 0.15 ms natively with five windows; the Python bridge will be slower. Coordinates start top-left there and bottom-left in AppKit.
  - **Windows:** no permission needed. Use the "extended frame bounds" from the DWM API, since the plain window rectangle includes invisible borders and pets would float. Listen for move events instead of checking constantly.
  - **Both:** compute which edges are *actually visible*, or pets walk on hidden windows. Mixed-resolution monitors are the classic bug source, so test them first.
- **Guardrail:** Never moves *your* windows. Shimeji's "throw the window" trick needs Accessibility on Mac and annoys people: off, and maybe never.

### 7.2 Feels the world
- **What and why:** Yawns late at night, carries an umbrella when it rains, looks weary on low battery and perks up when plugged in.
- **Feasibility:** *Easy*. The `psutil` library reads the battery on both. For weather, let the user type a city rather than asking for location, and check the weather service's terms before any commercial use.
- **Guardrail:** Ambient only. The low-battery pose appears once, before the system's own warning.

### 7.3 Touch and throw
- **What and why:** Pet it, pick it up, fling it, let it chase the pointer. Good weight and landing do more for charm than twenty extra animations.
- **Feasibility:** *Easy*. A simple physics loop in plain Python is enough; no physics library.
- **Guardrail:** Pointer chasing only in Playful, and it always stops short of the pointer.

### 7.4 Pets that know each other
- **What and why:** They greet, nap in a pile, share a snack, race. Friendships form over time, so your pair behaves differently from anyone else's.
- **Feasibility:** *Moderate*. One "director" picks pairs and plays a shared scene; pets do not think independently. Works with imported pets because scenes use only standard clips.
- **Guardrail:** Three pets by default, with a limit you can raise. Only one pet moves at a time in Calm. Shimeji's self-cloning is off.

### 7.5 Toys and furniture
- **What and why:** A ball, a cushion, a cardboard box, a plant that grows with your focus time. A bed also gives the pet a home corner, which solves the "it's in my way" problem.
- **Feasibility:** *Easy to moderate*. Each prop is its own small window, using the same drawing code as pets.
- **Guardrail:** Props stay where you put them, and tidy away together with one click.

### 7.6 Sound-aware
- **What and why:** Covers its ears when audio is loud, whispers when the room is quiet.
- **Feasibility:** Speaker level is *easy on Windows* and needs an audio-capture permission on Mac. Microphone level needs permission on both.
- **Guardrail:** **I'd skip the microphone.** The indicator light would be on all day, which costs far more trust than the feature earns.

---

## 8. Progress without pressure

**The principle:** *time adds, nothing takes away.* One product manager described a hungry-pet mechanic where taps stayed high while 7-day and 30-day retention fell. A 20-person study of a pet on a water bottle found that badly timed prompts "manufactured guilt". **[S]** Both are small pieces of evidence, but they point the same way, and Bongo Cat shows that gentle rewards work.

### 8.1 Mood that mirrors, never judges
- **What and why:** Rested, curious, cosy, proud. Mood follows the time of day and how you've worked. Take a week off and it is simply happy to see you.
- **Feasibility:** *Easy*. A few numbers saved locally.
- **Guardrail:** No hunger, sickness, death or lost streaks. Sadness is never used as a prompt.

### 8.2 Focus minutes earn decorations
- **What and why:** Props, hats, colours and room themes arrive as small presents after focus sessions.
- **Feasibility:** *Easy*.
- **Guardrail:** Characters are never locked. A setting, **"Unlock everything"**, opens every decoration at once, which keeps the everything-available promise honest. No random loot boxes and no purchases.

### 8.3 Scrapbook
- **What and why:** Once a week, one illustrated page: hours focused, builds finished, the best nap spot. People keep apps that hold their memories. It is also naturally shareable.
- **Feasibility:** *Easy*. Drawn from local records and saved as a picture.
- **Guardrail:** Waits in the menu. Never compares you with last week.

### 8.4 Badges with a sense of humour
- **What and why:** "Stood on 100 windows." "Survived a 9-hour render." Reward odd moments, not output.
- **Feasibility:** *Easy*.
- **Guardrail:** Shown at the next natural pause, never mid-task.

### 8.5 Two-minute games
- **What and why:** Fetch with a real ball, or hide-and-seek behind your windows. The second is only possible because we know where windows are.
- **Feasibility:** *Moderate*.
- **Guardrail:** Offered only on breaks. Ends by itself.

---

## 9. Creator ecosystem

### 9.1 `.petpack`: one file, one double-click
- **What and why:** Double-click to preview and add. Right-click a pet to export it.
- **Feasibility:** *Easy*. A zip with `pet.json`, image sheets, sounds and credits. Register the file type at install time on both systems.
- **Guardrail:** **Packs contain data only, never code**, so opening a stranger's pack is safe. Export asks for artist and licence, and warns before re-sharing an imported character whose licence is unknown.

### 9.2 Shimeji converter
- **What and why:** Opens the door to thousands of existing characters without Java or folder surgery.
- **Feasibility:** *Moderate*. I read the original config files:

| Shimeji part | How to convert it |
|---|---|
| 46 standard images | Direct mapping to our clips |
| `Pose`: image, anchor, velocity, duration | Direct. One tick is 40 ms **[S]** |
| Action types Stay, Move, Animate, Sequence, Select | Direct |
| Ten built-in actions (Fall, Jump, Dragged, Breed, WalkWithIE, ThrowIE…) | Rewrite each one. Window-moving ones become normal walks |
| `Frequency`, `Condition`, `NextBehavior` | Weighted choices in our behaviour data |
| `${…}` and `#{…}` formulas (JavaScript; `#` re-evaluates every frame) **[S]** | A small safe reader for maths, comparisons and known names. **Never run them as code** |
| "activeIE" (the active window) | Any window under the pet |

  Most packs change only the images and use the standard config, so those should convert first. Older packs use Japanese tag names, so support both. The original licence allows reuse with credit **[S]**, but each *character's* art belongs to its artist: import for personal use, and don't bundle.
- **Guardrail:** Show a short plain report: "38 of 41 behaviours converted. 3 were simplified." Never fail silently.

### 9.3 Visual behaviour editor
- **What and why:** The cards from 4.5, opened up: triggers, conditions, chances, sequences, with a live pet beside them.
- **Feasibility:** *Moderate* as cards, *hard* as a node graph. Stay with cards. They are easier to read and cover most needs.
- **Guardrail:** Test in a preview box, not on your desktop.

### 9.4 Python plugins
- **What and why:** Real reach for developers: "my pet dances when a pull request is merged." This is where Python beats Shimeji's XML.
- **Feasibility:** *Hard to do safely*. Python cannot be sandboxed from inside, and a packaged app contains only the libraries bundled with it. So run plugins as a **separate process** that talks to the app through the same local channel as `pet run`. A plugin can then be written in any language, and a crash can't take the pet down.
- **Guardrail:** Off by default, installed separately from packs, with a plain warning that plugins can do anything a normal program can.

### 9.5 Community gallery
- **What and why:** Browse and add pets inside the app.
- **Feasibility:** *Moderate* technically: a public list of packs hosted on GitHub needs no server. The real work is **moderation and copyright complaints**, forever.
- **Guardrail:** Start with a hand-picked list. Open uploads only if there is someone to look after them.

---

## 10. Social and streaming

Anything live between two people needs a server, which means cost, abuse handling and privacy duties. So the first step avoids one.

### 10.1 Pet postcards
- **What and why:** Export your pet with a message as one small file. On a friend's screen it walks in, delivers the note and goes home.
- **Feasibility:** *Easy*. A `.petpack` with a note and a visit script. No server or account.
- **Guardrail:** You accept each visit. Guests leave after a few minutes.

### 10.2 Live visits
- **What and why:** A friend's pet drops in and plays with yours. The strongest reason to invite someone.
- **Feasibility:** *Hard*. Needs a small relay server and friend codes. Send only pet state (position, pose, mood), never screen contents or window names.
- **Guardrail:** Friends only, one guest at a time, automatically refused during focus.

### 10.3 Focus together
- **What and why:** Four people, one timer, everyone's pets working at a shared desk. Company without a video call.
- **Feasibility:** *Moderate to hard*: same relay as 10.2, with a shared clock.
- **Guardrail:** Shows "focusing" or "on a break", never which app. No chat during sessions.

### 10.4 Stream triggers
- **What and why:** Channel points feed the pet; chat makes it dance. Streamers show an app to many people at once.
- **Feasibility:** *Moderate*. Twitch's EventSub connects straight from a desktop app with no server **[S]**. YouTube is harder: 10,000 quota units a day by default, 5 per chat-stream call **[S]**, so do Twitch first.
- **Guardrail:** Cooldowns, an allowed-actions list, and no viewer text on screen without a filter.

### 10.5 Stream window
- **What and why:** A plain-background window that OBS can capture, so viewers see the pet without the rest of your desktop.
- **Feasibility:** *Easy*. The same drawing code in an ordinary window.
- **Guardrail:** Private bubbles, such as reminders and build names, never appear in it.

---

## 11. Packaging and distribution

### Recommended pipeline

**PyInstaller in folder mode, then a DMG on Mac and Inno Setup on Windows, built by GitHub Actions on both systems.**

| Tool | Verdict |
|---|---|
| **PyInstaller 6.22** | **Use this.** The most widely used, with ready support for Qt and pyobjc. Its licence allows closed-source apps. |
| Briefcase 0.4 | Good runner-up. Makes installers and handles signing itself, with fewer ready fixes for awkward libraries. |
| Nuitka 4.4 | Compiles to C: slower builds, harder to debug. Now AGPL, with an exception that allows closed-source output **[S]**. Also what Qt's own `pyside6-deploy` uses. Try it later if startup is slow. |

- **Folder mode, not one-file.** One-file unpacks itself at each launch, and PyInstaller 7 will *block* it for Mac apps **[S]**. Users still see one icon: the `.app` on Mac, a Start menu shortcut on Windows.
- **No cross-building.** Windows apps must be built on Windows. **[S]** You also need real Windows testing.
- **Versions checked today:** PySide6 6.12.1 needs **macOS 14+** and Python 3.10–3.15; pyobjc 13.1 needs Python 3.11+ **[S]**. Use **Python 3.13**, which this Mac already has.

### Rules from day one

1. **One file knows about paths.** Only `paths.py` may mention `sys._MEIPASS`, `importlib.resources` or a user folder.
2. **The app folder is read-only.** Writing inside a Mac app breaks its signature; Program Files is locked on Windows.
3. **User data has its own home**, found with `platformdirs`: `~/Library/Application Support/<App>` on Mac, `%LOCALAPPDATA%\<App>` on Windows.
4. **Built-in and user pets load through the same code**, with IDs such as `builtin:mochi` and `user:mochi`. Editing a built-in pet saves a small layer in the user folder.
5. **Save files carry a version number**, are written to a temporary file and then swapped in, and keep one backup.
6. **All system code sits behind one interface** in `platform/`. Nothing else imports pyobjc or Win32.
7. **Prefer `ctypes` to pywin32** for the few Windows calls needed.
8. **No dynamic imports** of our own modules: packagers can't see them.
9. **Build the packaged app from the first milestone**, on both systems, and run it on a machine without Python.
10. **Freeze the app's name and bundle ID early.** Permissions and saved data are tied to them.

### Keeping it lean

- No WebEngine and no QML. Leave out unused Qt modules, translations and plugins. The Essentials wheel is 116 MB on Mac before trimming.
- Sound effects (QtMultimedia) live in the larger Addons package. Bundle only that module, or play sounds with native calls.
- Build for Apple silicon only unless you need Intel Macs; one architecture is far smaller.
- Don't use UPX compression. PyInstaller's docs say compressed files can't be signed on Mac **[S]**, and it can set off antivirus on Windows.
- Goal: under 150 MB installed. To be measured in the first milestone.

### Permissions: ask for nothing at first

| Feature | Mac | Windows |
|---|---|---|
| Walk on windows, front app, idle time, typing count | **None [T]** | None, though key-only counts need extra care |
| Music and Spotify status | Automation prompt per app | None |
| System audio level | Audio-capture prompt | None |
| Window titles | Screen Recording: **avoid** | None, but still private |
| Moving other apps' windows | Accessibility: **avoid** | None, but still rude |

Ask only when the user turns a feature on, and explain why first. One trap: with ad-hoc signing (the free, no-account kind), macOS sees each update as a new app, so **permissions are lost with every update** **[S]**.

### Gatekeeper and SmartScreen

| | Friends and personal use | Public release |
|---|---|---|
| **Mac** | Ad-hoc signed. First launch is blocked; the user opens System Settings → Privacy & Security → **Open Anyway**. The old right-click trick was removed in macOS 15 **[S]** | Apple Developer Program, $99 a year. Sign with Developer ID, turn on the hardened runtime, notarise, staple, then make the DMG |
| **Windows** | Unsigned. SmartScreen shows "More info → Run anyway". PCs with Smart App Control on may block it outright, with no per-app exception reported **[S]** | **Microsoft Store as MSIX**: signed by Microsoft, no SmartScreen warning **[S]** |
| **Windows, outside the Store** | | A signed installer still builds reputation slowly. Azure Artifact Signing is about $10 a month, but *individuals* must be in the US or Canada **[S]** |

- MSIX trap: files saved to AppData are normally **deleted on uninstall** **[S]**. Offer "Export all my pets" and check Microsoft's newer data-keeping option.
- This Mac has no signing certificate installed today **[T]**, so friends-and-family builds are the starting point.

---

## 12. First step before the MVP: a short risk test

Five small throwaway experiments. If 1 or 2 fails, the plan changes before much is built.

| # | Prove that… | Pass mark |
|---|---|---|
| 1 | A PySide6 pet floats above normal windows, on every desktop, without taking focus | Works on Mac and Windows 11 |
| 2 | **Clicks pass through transparent pixels.** Qt has had a Mac regression here **[S]** | Pet clickable, area around it not. Fallback: switch click-through on and off as the pointer enters the pet |
| 3 | A pet stays on a window while it is dragged | No visible sliding, including on mixed-resolution screens |
| 4 | CPU use is acceptable from Python | Within the section 3 targets |
| 5 | The *packaged* app does all of this on a clean machine | Same result, no Python installed |

**If 1 or 2 fails:** keep Python for the brain and editor, and draw pets with native windows through pyobjc and Win32. The `platform/` layer exists so that this swap is possible.

---

## 13. Roadmap

Scores: delight and ease, 1 to 5. Grouped by release, highest combined score first.

| Feature | Delight | Ease | Release |
|---|---|---|---|
| Quiet Engine (3) | 5 | 4 | **MVP** |
| Touch and throw (7.3) | 5 | 4 | **MVP** |
| Any-picture pet (4.2) | 5 | 4 | **MVP** |
| Typing rhythm (5.2) | 5 | 4 | **MVP** |
| Shoulder tap (6.1) | 5 | 4 | **MVP** |
| Focus companion, care nudges (6.2, 6.3) | 4 | 5 | **MVP** |
| Leave and return (5.3) | 4 | 5 | **MVP** |
| Personality sliders (4.5) | 4 | 4 | **MVP** |
| `.petpack` (9.1) | 4 | 4 | **MVP** |
| Every window is terrain (7.1) | 5 | 3 | **MVP** |
| Import wizard and Shimeji images (4.3, 9.2) | 5 | 3 | **MVP** |
| Thirty built-in pets, body-family core (4.1, 4.4) | 5 | 2 | **MVP** |
| App awareness, weather, battery (5.1, 7.2) | 4 | 5 | V2 |
| Toys, decorations, scrapbook, badges (7.5, 8.1–8.4) | 4 | 4 | V2 |
| Drop zone, pocket (6.4, 6.5) | 4 | 4 | V2 |
| Pet postcards, stream window (10.1, 10.5) | 4 | 4 | V2 |
| Pets that know each other (7.4) | 5 | 3 | V2 |
| Behaviour sets (4.5) | 5 | 3 | V2 |
| Card editor, full Shimeji behaviours (9.2, 9.3) | 4 | 3 | V2 |
| Mix-and-match creator, opened to users (4.4) | 5 | 2 | V2 |
| Music reactions (6.6) | 4 | 2 | V2 |
| Optional AI chat (5.5) | 3 | 3 | V2, late |
| Twitch triggers (10.4) | 4 | 3 | V3 |
| Gallery (9.5) | 4 | 2 | **MVP** |
| Live visits, focus together (10.2, 10.3) | 5 | 1 | V3 |
| Clipboard helper, mini-games (5.4, 8.5) | 3 | 3 | V3 |
| Plugins (9.4) | 3 | 2 | V3 |
| Reacting to loud audio (7.6) | 2 | 3 | V3, or never |

**What each release promises**

- **MVP: "My own pet, on my own windows, and it doesn't annoy me."** Thirty pets, four kinds of import, sharing, focus timer, build alerts, installers for friends on both systems.
- **V2: "It has a life."** Creator, friendships, furniture, scrapbook, about 40 pets. Signed public release.
- **V3: "It knows my friends."** Visits, streaming, plugins, 100 or more pets.

**Order inside the MVP:** risk test → one pet with physics → windows as terrain → Quiet Engine → timer, nudges and shoulder tap → importers → sliders and pack files → remaining pets → installers.

**Leave out for good:** microphone listening, clipboard watching, reading screen contents, moving the user's windows, loot boxes, guilt mechanics.

---

## 14. Folder structure

**In the project** (everything here ships read-only)

```
DesktopPet/
├── pyproject.toml
├── docs/                     research, spec, design
├── src/petapp/
│   ├── __main__.py
│   ├── paths.py              the only file that knows where things live
│   ├── engine/               physics, behaviour, clips, director. No Qt, no OS code
│   ├── platform/
│   │   ├── base.py           the shared interface
│   │   ├── macos.py          pyobjc
│   │   └── windows.py        ctypes
│   ├── quiet/                presence levels, interruption budget
│   ├── pets/                 loading, validation, user layers
│   ├── importers/            shimeji, sheet, animated, single picture
│   ├── features/             focus, nudges, shoulder tap
│   ├── ui/                   pet window, settings, import wizard
│   ├── cli/                  the `pet` command
│   └── resources/
│       ├── pets/             ◄ BUILT-IN pets, read-only
│       │   └── mochi/        pet.json, sheet.png, sounds/, CREDITS
│       ├── icons/
│       └── sounds/
├── art/                      source artwork, never shipped
├── tests/
│   └── fixtures/             small sample packs, including broken ones
└── packaging/
    ├── app.spec
    ├── macos/                entitlements, DMG settings
    └── windows/              Inno Setup script, MSIX manifest
```

**On the user's computer** (everything here is theirs and survives updates)

```
~/Library/Application Support/<App>/      Mac
%LOCALAPPDATA%\<App>\                     Windows
├── settings.json
├── progress.db               focus minutes, badges, scrapbook
├── pets/                     ◄ CREATED and IMPORTED pets
│   └── <id>/                 same layout as a built-in pet, plus source.json
├── overrides/                ◄ changes to built-in pets, as small layers
│   └── builtin.mochi.json
├── plugins/                  V3
├── backups/
└── logs/
```

Caches go in the system's cache folder and can be deleted safely. The engine folder has no Qt or system code, so its physics and behaviour can be tested without a screen.

---

## 15. Biggest risks

1. **Art, not code.** The art will be free or AI-assisted, so the risk is quality and consistency. Body families and a human check on every pet are the answer.
2. **Qt overlays.** The closest project gave up on it. Hence the risk test.
3. **Windows is half the product.** It needs a real Windows 11 PC, ideally with two monitors.
4. **Scope.** This document lists 37 features. The MVP must stay at its roadmap rows.
5. **Other people's characters.** The app is free, but that is not permission: bundle and host only characters whose owners allow it. Non-commercial ones such as Hatsune Miku become possible, after checking with the owner.

---

## 16. Sources

**Read directly**
- Shimeji-ee config, source and licence: <https://github.com/gil/shimeji-ee>
- Shijima-Qt notice and source: <https://github.com/pixelomer/Shijima-Qt>
- VPet licence and art terms: <https://github.com/LorisYounger/VPet>
- PyInstaller change log: <https://github.com/pyinstaller/pyinstaller/blob/develop/doc/CHANGES.rst>
- Nuitka licence and exception: <https://github.com/Nuitka/Nuitka>
- Package versions, sizes and licences: <https://pypi.org> (PySide6, PyQt6, pyobjc, PyInstaller, Nuitka, Briefcase)
- Claude Haiku 5.5 pricing: <https://platform.claude.com/docs/en/models/haiku-5-5/overview>

**Read through an assistant's page summary**
- Steam pages: [Desktop Mate](https://store.steampowered.com/app/3301060/Desktop_Mate/), [VPet](https://store.steampowered.com/app/1920960/VPet_Simulator/), [Bongo Cat](https://store.steampowered.com/app/3419430/Bongo_Cat/), [Desktop Pet Engine](https://store.steampowered.com/app/3765610/)
- [Microsoft: code signing options](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options) and [Artifact Signing](https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart)
- [PyInstaller usage](https://pyinstaller.org/en/stable/usage.html), [pyside6-deploy](https://doc.qt.io/qtforpython-6/deployment/deployment-pyside6-deploy.html), [YouTube quota](https://developers.google.com/youtube/v3/determine_quota_cost)

**From search summaries only (check before relying on them)**
- [Desktop Mate developer on custom models](https://steamcommunity.com/app/3301060/discussions/0/783166243925445755), [Bongo Cat player counts](https://steambase.io/games/bongo-cat/steam-charts)
- [PyQt licence FAQ](https://riverbankcomputing.com/commercial/license-faq), [UPX and Mac signing](https://pyinstaller.org/en/v5.3/feature-notes.html), [RunCat and battery](https://www.ctrl.blog/entry/macos-runcat/)
- [Gatekeeper change in macOS 15](https://developer.apple.com/news/?id=saqachfa), [permissions and ad-hoc signing](https://developer.apple.com/forums/thread/795739)
- [Clipboard privacy](https://mjtsai.com/blog/2025/05/12/pasteboard-privacy-preview-in-macos-15-4), [now-playing change](https://github.com/ungive/mediaremote-adapter), [Apple's Python kit](https://apple.github.io/python-apple-fm-sdk)
- [Smart App Control](https://support.microsoft.com/en-us/topic/what-is-smart-app-control-285ea03d-fa88-4d56-882e-6698afdb7003), [free Store registration](https://blogs.windows.com/windowsdeveloper/2025/09/10/free-developer-registration-for-individual-developers-on-microsoft-store/), [Artifact Signing price](https://azure.microsoft.com/en-us/pricing/details/artifact-signing/), [MSIX and AppData](https://learn.microsoft.com/en-us/windows/msix/desktop/flexible-virtualization)
- [Qt click-through bug](https://bugreports.qt.io/browse/QTBUG-54830), [Twitch EventSub](https://dev.twitch.tv/docs/eventsub/handling-websocket-events/), [YouTube chat stream](https://developers.google.com/youtube/v3/live/docs/liveChatMessages/streamList)
- [Gamification and retention](https://www.mindtheproduct.com/why-gamification-kills-the-products-its-supposed-to-save/), [FocusBuddy study](https://arxiv.org/pdf/2609.00412)
