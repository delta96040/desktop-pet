# AnyPets' website (design approved 2026-12-24: "A with B's live pets")

- **Idea**: the page is a matchbox. Scrolling opens it, and the cat inside does what the app's pets do. Then all 30 boxes, whose pets come out and live on the page.
- **Colour**: the Matchbox palette from `DESIGN.md`. One flat colour per scene: red, teal, gold, navy, sand, red, paper, ink. Gold is the accent on the last download button and the step numbers.
- **Type**: Futura Condensed ExtraBold on a Mac, Impact on Windows, the system font for the rest. Nothing is downloaded. Words are measured and shrunk to fit, so another font can't break the layout.
- **Flow**: the box opens, Walk, Climb, Hang, Hush, thirty boxes, other features, downloads with install steps. Both downloads are at the top and at the end, with the visitor's own system first.
- **Signature**: pets stand on the real letters and boxes, and hold on to the side when thrown.
- **Copy**: plain and checked against the app. Honest about the warnings from Apple and Microsoft, and that Windows has only been tested automatically (change that line once someone has tried it).
- **Rules**: no outside requests, no cookies, no tracking. The owner's name and email stay off the page. Pets never stand in front of the downloads or install steps. Reduce Motion gets still scenes. Works from 375 px up. A phone gets "Send this to your computer".

## Files
- `site/public/` is exactly what goes online. A pet's pictures load only when it comes out.
- `site/make_assets.py` makes the pictures from the app's own pets, and puts the app's version in the download links. Run it after a new release. Git leaves out `assets/pets/`, because `--quick` makes it again in a few seconds.
- `site/publish.sh` puts `site/public` online.
- `site/mockups/` (on the owner's Mac only) holds the three directions.
