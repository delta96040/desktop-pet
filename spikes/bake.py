"""Throwaway: render the tabby's test clips to one transparent sheet, using headless Chrome."""
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SIZE, COLS = 256, 24
# clip: (pose, turn, frames, seconds in one loop)
CLIPS = [(0, -0.3, 24, 2 * math.pi), (1, 0.95, 12, 2 * math.pi / 7), (3, -0.3, 12, 2 * math.pi / 1.4)]


def main(pet: int, out: Path) -> None:
    js = (ROOT / "design/mockups/pets3d.js").read_text()
    calls = "".join(
        f"d({col},{row},{pose},{yaw},{col * secs / n});"
        for row, (pose, yaw, n, secs) in enumerate(CLIPS)
        for col in range(n)
    )
    html = f"""<!doctype html><body style="margin:0"><script>{js}
    const d=(x,y,pose,yaw,t)=>{{const c=document.createElement('canvas');c.width=c.height={SIZE};
    c.style.cssText=`position:absolute;left:${{x*{SIZE}}}px;top:${{y*{SIZE}}}px`;document.body.append(c);
    draw3d(c,{pet},{{pose,yaw,t}});}};{calls}</script>"""
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "p.html"
        page.write_text(html)
        subprocess.run(
            [CHROME, "--headless=new", "--use-angle=metal", "--enable-gpu", "--hide-scrollbars",
             "--default-background-color=00000000", f"--user-data-dir={tmp}/profile",
             f"--window-size={COLS * SIZE},{len(CLIPS) * SIZE}", "--virtual-time-budget=3000",
             f"--screenshot={out}", page.as_uri()],
            check=True, timeout=50, capture_output=True,
        )
    sheet = Image.open(out).convert("RGBA")
    first = sheet.crop((0, 0, SIZE, SIZE)).getchannel("A")
    corner = sheet.getpixel((2, 2))[3]
    print("sheet", sheet.size, "corner alpha", corner, "pet box in frame", first.getbbox())
    assert corner == 0 and first.getbbox(), "background is not transparent, or the pet is missing"


if __name__ == "__main__":
    main(int(sys.argv[1]), Path(sys.argv[2]).resolve())
