"""Twitch mode, against a pretend Twitch on this computer."""
import time

import pytest
from PySide6.QtNetwork import QHostAddress, QTcpServer
from test_settings import wait
from test_window import Easy, app  # noqa: F401

from petapp.features.stream import Guests, channel_of, pick, read
from petapp.store import load
from petapp.ui import chat


@pytest.mark.parametrize("typed,name", [
    ("Ninja", "ninja"), (" https://www.twitch.tv/Some_One?x=1 ", "some_one"), ("m.twitch.tv/abc/videos", "abc"), ("#abc", "abc"),
    ("@abc", "abc"), ("", ""), ("two words", ""), ("a\r\nJOIN #b", ""), ("ü", ""), ("x" * 26, "")])
def test_channel_names(typed, name):
    assert channel_of(typed) == name


def test_reading_lines():
    m = read("@badge-info=;display-name=Zoë_K;color=#FF :zoe_k!zoe_k@zoe_k.tmi.twitch.tv PRIVMSG #abc :hello :) there\r\n")
    assert (m.command, m.who, m.name, m.text) == ("PRIVMSG", "zoe_k", "Zoë_K", "hello :) there")
    assert read("PING :tmi.twitch.tv").text == "tmi.twitch.tv" and read(":tmi.twitch.tv 001 justinfan1 :Welcome").command == "001"
    for odd in ("", "@", ":", "@a", "@display-name=\u202eevil\x00 :a!a PRIVMSG #b :c", "@;;;= : :"):
        assert all(c.isprintable() for c in read(odd).name)


def test_who_gets_a_pet():
    g = Guests(most=5, quiet=5)
    assert all(g.welcome(w, 0) == (True, "") for w in "abcde")
    assert g.welcome("f", 30) == (False, "")                  # full, and everyone spoke just now
    g.welcome("a", 50)
    assert g.welcome("f", 70) == (True, "b")                  # the quietest makes room
    assert g.welcome("nightbot", 70) == (False, "")
    g.barred.add("a")
    assert g.welcome("a", 71) == (False, "")
    assert sorted(g.gone(320)) == ["c", "d", "e"] and set(g.heard) == {"a", "f"}
    g.most = 1
    assert g.gone(321) == ["a"]
    assert pick("zoe", ["x", "y", "z"]) == pick("zoe", ["x", "y", "z"])
    assert Guests.saved({"most": 9999, "quiet": "x"}) == Guests(10, 10)


class Twitch:
    def __init__(self):
        self.server, self.got, self.lines = QTcpServer(), None, []
        self.server.listen(QHostAddress.SpecialAddress.LocalHost)
        self.server.newConnection.connect(self.take)

    def take(self):
        self.got = self.server.nextPendingConnection()
        self.got.readyRead.connect(lambda s=self.got: self.lines.extend(bytes(s.readAll().data()).decode().splitlines()))

    def send(self, text):
        self.got.write(text.encode() if isinstance(text, str) else text)

    def says(self, who, text, name=""):
        self.send(f"@display-name={name or who} :{who}!{who}@x PRIVMSG #abc :{text}\r\n")


@pytest.fixture
def twitch(app, monkeypatch):
    t = Twitch()
    monkeypatch.setattr(chat.Chat, "host", "127.0.0.1")
    monkeypatch.setattr(chat.Chat, "port", t.server.serverPort())
    monkeypatch.setattr(chat.Chat, "secure", False)
    yield t
    app.stream.stop()
    t.server.close()


def connect(app, twitch):
    app.open_stream()
    w = app.stream_window
    w.channel.setText("twitch.tv/ABC")
    w.go.click()
    assert "Connecting" in w.say.text()
    wait(lambda: any(x == "JOIN #abc" for x in twitch.lines))
    twitch.send(":justinfan1!x JOIN #abc\r\n@room-id=1 :tmi.twitch.tv ROOMSTATE #abc\r\n")
    wait(lambda: app.stream.chat.state == chat.ON)
    return w


def test_from_connecting_to_leaving(app, twitch):
    assert app.stream.chat.state == chat.OFF and app.stream.chat.socket is None      # nothing happens until you ask
    w = connect(app, twitch)
    assert any(x.startswith("NICK justinfan") for x in twitch.lines) and not any(x.startswith("PASS") for x in twitch.lines)
    assert "Waiting for someone" in w.say.text() and w.go.text() == "Disconnect" and w.channel.text() == "abc"
    twitch.send("PING :hello\r\n")
    wait(lambda: "PONG :hello" in twitch.lines)
    twitch.says("zoe", "hi all", "Zoe")
    twitch.says("nightbot", "buy things")
    twitch.says("ann", "!pet ferris")
    wait(lambda: len(app.stream.pets) == 2)
    zoe, ann = app.stream.pets["zoe"], app.stream.pets["ann"]
    assert zoe.isVisible() and zoe.label == "Zoe" and ann.kind == "ferris" and "2 viewers" in w.say.text()
    assert list(app.out) == ["tabby"] and not app.full                               # yours are counted apart
    ann.pet.body.state = "ground"
    twitch.says("ann", "!DANCE please")
    wait(lambda: ann.pet.dancing > 0)
    w.names.click()
    assert zoe.label == ""
    app.set_size(100)
    app.set_look("toy")
    assert zoe.files.tall == app.files_of(zoe.kind).tall
    app.hide_or_show()
    assert not zoe.isVisible()
    app.hide_or_show()
    assert zoe.isVisible()
    app.save()
    text = app.file.read_text().lower()
    assert "zoe" not in text and "ann\"" not in text and load(app.file)["stream"] == {"channel": "abc", "names": False, "most": 10, "quiet": 10}
    w.go.click()
    assert not app.stream.pets and not zoe.isVisible() and app.stream.chat.state == chat.OFF and "no Twitch login" in w.say.text()
    again = Easy()
    assert again.stream.channel == "abc" and not again.stream.running               # it never connects by itself


def test_sending_someone_away_lasts(app, twitch):
    connect(app, twitch)
    twitch.says("rude", "!!!", "Rude")
    wait(lambda: "rude" in app.stream.pets)
    items = app.stream.pets["rude"].own_items()
    assert items[0].text == "Keep Rude away"
    items[0].action()
    twitch.says("rude", "again")
    twitch.says("zoe", "hi")
    wait(lambda: "zoe" in app.stream.pets)
    assert "rude" not in app.stream.pets


def test_quiet_viewers_go_home(app, twitch):
    connect(app, twitch)
    twitch.says("zoe", "hi")
    wait(lambda: app.stream.pets)
    app.stream.guests.heard["zoe"] -= 601
    app.stream.tidy()
    assert not app.stream.pets


def test_a_channel_that_does_not_exist(app, twitch, monkeypatch):
    app.open_stream()
    w = app.stream_window
    w.channel.setText("two words")
    w.go.click()
    assert "isn't a channel name" in w.say.text() and not app.stream.running
    app.stream.chat.join.setInterval(300)
    w.channel.setText("nobodyhere")
    w.go.click()
    wait(lambda: app.stream.chat.state == chat.NOBODY)
    assert "no channel called nobodyhere" in w.say.text() and w.go.text() == "Connect" and w.channel.isEnabled()


def test_it_reconnects_and_the_pets_stay(app, twitch, monkeypatch):
    monkeypatch.setattr(chat, "WAITS", (0,))
    connect(app, twitch)
    twitch.says("zoe", "hi")
    wait(lambda: app.stream.pets)
    first, twitch.lines = twitch.got, []
    first.abort()
    wait(lambda: app.stream.chat.state == chat.LOST)
    assert "Can't reach Twitch" in app.stream_window.say.text() and app.stream.pets
    wait(lambda: "JOIN #abc" in twitch.lines)
    twitch.send("@a=1 :x ROOMSTATE #abc\r\n")
    wait(lambda: app.stream.chat.state == chat.ON)


def test_rubbish_from_the_other_end_does_no_harm(app, twitch, monkeypatch):
    monkeypatch.setattr(chat, "WAITS", (30,))
    connect(app, twitch)
    twitch.send(b"\xff\xfe\x00\r\n@display-name=" + b"\xe2\x80\xae" * 50 + b" :a!a PRIVMSG #abc :!pet ../../etc\r\n:PRIVMSG\r\n\r\n")
    for n in range(60):
        twitch.says(f"viewer{n}", "!pet " + "x" * 400, "W" * 300)
    wait(lambda: len(app.stream.pets) == 10)
    assert all(len(p.name) <= 25 for p in app.stream.pets.values())
    assert not any("etc" in p.kind for p in app.stream.pets.values())
    twitch.send(b"z" * 400_000)                         # one endless line
    wait(lambda: app.stream.chat.state == chat.LOST)


def test_home_use_pets_never_go_on_a_stream(app, twitch, monkeypatch):
    from dataclasses import replace
    e = app.library.entries["frog"]
    app.library.entries["own-hero"] = replace(e, id="own-hero", name="Hero", pet=replace(e.pet, owner="other"))
    app.library.entries["own-mine"] = replace(e, id="own-mine", name="Mine", pet=replace(e.pet, owner="mine"))
    assert "own-hero" not in app.stream.choice() and "own-mine" in app.stream.choice()
    assert app.stream.called("hero") == "" and app.stream.called(" MINE ") == "own-mine"
