"""Draws the personality, settings, welcome, community and other windows, without showing them. usage: draw_settings.py folder"""
import json
import os
import sys
import tempfile
import time
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
os.environ["PETAPP_DATA"] = tempfile.mkdtemp()
from PySide6.QtCore import QBuffer, Qt
from PySide6.QtWidgets import QApplication

from petapp.app import App
from petapp.features.alarms import Alarm
from petapp.ui.alarms_window import AlarmsWindow
from petapp.ui.box import still
from petapp.engine.nature import Nature
from petapp.ui.community_window import CommunityWindow
from petapp.ui.credits import CreditsDialog
from petapp.ui.more_window import MoreWindow
from petapp.ui.nature_window import LinesDialog, NatureWindow
from petapp.ui import chat
from petapp.ui.stream_window import StreamWindow
from petapp.ui.settings_window import AppsDialog, SettingsWindow
from petapp.ui.welcome_window import WelcomeWindow

out = Path(sys.argv[1])
qt = QApplication([])
app = App()


def snap(w, name):
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    w.show()
    end = time.monotonic() + 0.25
    while time.monotonic() < end:
        qt.processEvents()
        time.sleep(0.01)
    w.grab().save(str(out / f"{name}.png"))


def shared(url):
    b = QBuffer()
    b.open(QBuffer.OpenModeFlag.WriteOnly)
    still(app.library.entries[Path(url).stem].folder / "big.webp").save(b, "WEBP")
    return bytes(b.data())


for scheme, n in ((Qt.ColorScheme.Light, "light"), (Qt.ColorScheme.Dark, "dark")):
    qt.styleHints().setColorScheme(scheme)
    w = NatureWindow(app)
    w.show_pet("tabby")
    snap(w, f"nature-{n}")
    w.show_pet("monkey-king")
    w.fill(Nature(95, 80, 70, 20, 90, 70, 100))
    snap(w, f"nature2-{n}")
    snap(LinesDialog(app, "tabby", w), f"lines-{n}")
    app.quiet.rules.on = n == "light"
    w = SettingsWindow(app)
    snap(w, f"settings-{n}")
    snap(AppsDialog(app, w), f"apps-{n}")
    snap(CreditsDialog(app.library), f"credits-{n}")
    snap(MoreWindow(), f"more-{n}")
    app.stream.chat.state, app.stream.channel = (chat.OFF, "") if n == "light" else (chat.ON, "mychannel")
    snap(StreamWindow(app), f"twitch-{n}")
    app.stream.chat.state = chat.OFF
    app.desk.alarms.list = []
    snap(AlarmsWindow(app), f"noalarms-{n}")
    app.desk.alarms.list = [Alarm("07:30", "Wake up", "weekdays"), Alarm("13:00", "Lunch with the team downstairs", "daily", False), Alarm("18:45", "", "once")]
    snap(AlarmsWindow(app), f"alarms-{n}")
    w = WelcomeWindow(app)
    snap(w, f"welcome-{n}")
    w.chosen = "bolt"
    w.show_tips()
    snap(w, f"tips-{n}")
    app.verdict = replace(app.verdict, hidden="full screen")
    w.show_tips()
    snap(w, f"hiding-{n}")
    app.verdict = replace(app.verdict, hidden="")
    w = CommunityWindow(app)
    w.fill_mine()
    w.fetch.get = lambda url, _limit, done: done(shared(url), "")
    if n == "light":
        w.arrived(None, "missing")
    else:
        w.arrived(json.dumps({"format": 1, "pets": [{"id": i, "name": app.library.entries[i].name, "by": "Test artist", "ink": k}
                  for i, k in zip(("frog", "penguin", "ferris", "gertie"), ("pink", "gold", "navy", "cream"))]}).encode(), "")
    snap(w, f"community-{n}")
