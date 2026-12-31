"""What your hands do has to reach the crowd at once, and mean something."""
import json

from crowd.flx4 import Hands
from crowd.hands import Basses, Tease, eq_of, gain, newest, turned
from crowd.memory import Memory, called
from crowd.room import Room

from test_room import GROOVE, run

BEAT = 60 / 128


def test_knobs():
    assert gain(0) == 1 and gain(-26) == 0 and .45 < gain(-6.5) < .5 and abs(turned(64 / 127)) < .2 and turned(0) < -25
    assert eq_of([]) == {"low": 1, "mid": 1, "high": 1} and eq_of([["TRIM", 0.0], ["HIGH", 0.0], ["MID", 0.0], ["LOW", -26.0]])["low"] == 0
    assert eq_of([["LOW", 0.0]], {"low": -26})["low"] == 0  # the controller is ahead of the window
    s = eq_of([["VOCAL", 0.0], ["INST", 0.0], ["DRUMS", -26.0]])
    assert s["low"] < .35 and s["mid"] == 1


def test_the_controller_is_ahead_but_not_stubborn():
    assert newest(1.0, (.2, 10.0), 10.3) == .2 and newest(1.0, (.2, 10.0), 12.0) == 1.0 and newest(.22, (.2, 10.0), 90) == .2 and newest(.5, None, 1) == .5 and newest(None, (.2, 1), 99) == .2


def tease(t, beats, low=1.0, kick=.9, loop=None):
    out = []
    for _ in range(int(beats * BEAT / .05)):
        m = t.step(.05, BEAT, low, kick, loop)
        if m:
            out.append(m)
    return out


def test_taking_the_bass_out_and_giving_it_back_is_a_drop():
    t = Tease()
    assert tease(t, 16) == [] and t.tension < .05
    assert tease(t, 12, low=0) == [] and t.tension > .6
    got = tease(t, 2)
    assert len(got) == 1 and got[0]["made"] and got[0]["power"] > .6 and t.tension < .05
    tease(t, 2, low=0)
    assert tease(t, 2) == []  # a quick flick is not a drop
    assert tease(t, 16, low=0, kick=.1) == [] and tease(t, 2) == []  # nor is it when the song has no bass here


def test_a_loop_that_gets_shorter_winds_them_up():
    t = Tease()
    for n in (4, 2, 1, .5):
        assert tease(t, 4, loop=n) == []
    assert t.tension > .7 and len(tease(t, 3)) == 1
    assert tease(t, 8, loop=4) == [] and tease(t, 3) == []  # an ordinary loop is only a loop


def test_whose_bass():
    b = Basses()
    go = lambda a, c, beats: [m for m in (b.step(.05, BEAT, {1: a, 2: c}) for _ in range(int(beats * BEAT / .05))) if m]
    assert go(1, 0, 16) == [] and [m["kind"] for m in go(0, 1, 2)] == ["bass swap"]
    assert go(1, 1, 12) == [] and [m["kind"] for m in go(1, 1, 30)] == ["mud"]
    assert b.step(.05, BEAT, {1: 1.0}) is None and b.has == 1


def test_the_room_cares_about_bass():
    for kind, sign in (("bass swap", 1), ("mud", -1)):
        r = Room("club", 2)
        r.strict = .7
        r.new_song({"title": "a", "genre": "house", "bpm": 126})
        run(r, 30)
        before = r.hype
        r.step(.1, GROOVE, [{"kind": kind, "power": .6}], {})
        assert (r.hype - before) * sign > 1, kind


def test_a_fader_on_the_controller_counts_at_once(tmp_path):
    from test_show import deck, play, show
    s = show(tmp_path)
    s.flx4.connected = "DDJ-FLX4"
    import time
    now = time.monotonic()
    play(s, [deck(1, "Warm Up"), deck(2, "Sunset")], now) if play.__code__.co_argcount == 3 else s.saw({"decks": [deck(1, "Warm Up"), deck(2, "Sunset")], "cross": .5}, now)
    s.playing = {1, 2}
    s._mix(now)
    assert s.air[1] == 1
    s.hands.message(0xB0, 0x13, 0, now + .1)
    s._mix(now + .1)
    assert s.air[1] == 0 and s.air[2] == 1  # before rekordbox's window has shown it
    s._mix(now + 3)
    assert s.air[1] == 1  # rekordbox still shows it open, so it is


def test_they_remember_other_nights(tmp_path):
    m = Memory(tmp_path / "memory.json")
    song = {"title": "NERO - Promises (STAR SEED Remix)", "artist": "x", "genre": "dubstep", "bpm": 140}
    assert called(song["title"]) == "Promises" and called("Sunset feat. Somebody") == "Sunset" and called("x" * 50) == ""
    m.played(song, 80, "2026-12-29")
    assert m.of(song, "2026-12-29") == "" and m.of(song, "2026-12-30") == "favourite" and Memory(tmp_path / "memory.json").of(song, "2026-12-30") == "favourite"
    r = Room("warehouse", 1)
    r.memory = m
    r.new_song({"title": "a", "genre": "dubstep", "bpm": 140})
    run(r, 60)
    r.spots(called(song["title"]))
    r.new_song(dict(song))
    run(r, 5, {**GROOVE, "part": "Verse"})
    run(r, 5, {**GROOVE, "part": "Chorus"})
    kinds = [e["kind"] for e in r.events]
    assert "anthem" in kinds and any(e["kind"] == "scene" and e["what"] == "sing" for e in r.events) and any("Promises" in e.get("text", "") for e in r.events)
    (tmp_path / "bad.json").write_text("{not json")
    assert Memory(tmp_path / "bad.json").songs == {}
    assert len(json.loads((tmp_path / "memory.json").read_text())) == 2


def test_legs_get_tired_and_a_breather_helps():
    r = Room("warehouse", 5)
    r.strict = .6
    loud, soft = {"section": "drop", "energy": .95, "bpm": 134}, {"section": "breakdown", "energy": .2, "bpm": 134}
    for i in range(24):
        r.new_song({"title": str(i), "genre": "techno", "bpm": 134})
        run(r, 180, loud)
    assert r.legs < .4 and any("tired legs" in w["text"] for w in r.why) or r.legs < .1
    before = r.legs
    r.new_song({"title": "soft", "genre": "techno", "bpm": 132})
    run(r, 90, soft)
    assert r.legs > before + .2 and any("breath" in w["text"] or "rest" in w["text"] for w in r.why)
    fresh = Room("warehouse")
    fresh.back(json.loads(json.dumps(r.keep())))
    assert fresh.legs == r.legs


def test_heavy_music_gets_a_wall_of_death():
    for genre, wall in (("dubstep", True), ("house", False)):
        r = Room("warehouse", 3)
        r.new_song({"title": "a", "genre": genre, "bpm": 140})
        r.hype = 80
        r.call("pit", GROOVE)
        assert [e["wall"] for e in r.events if e["kind"] == "pit"] == [wall]


def test_messages_keep_their_time():
    h = Hands()
    h.message(0xB6, 0x1F, 127, 5.0)
    h.message(0xB1, 0x0F, 0, 6.0)
    assert h.moved == {(0, "cross"): (1.0, 5.0), (2, "low"): (0.0, 6.0)}


def test_a_move_wakes_the_show_and_the_screen(tmp_path):
    """Nobody waits for the next turn: a message from the controller makes a step at once, and the screen's question is answered by it."""
    import threading
    import time

    from test_show import deck, show
    s = show(tmp_path)
    s._run.set()
    threading.Thread(target=s._party, daemon=True).start()
    try:
        time.sleep(.1)
        n = s.steps
        s.nudge.clear()
        t = time.monotonic()
        s.hands.message(0x97, 1, 127)
        assert s.nudge.is_set() or s.steps != n
        assert s.wait_step(n) != n and time.monotonic() - t < .045
        assert s.wait_step(-1) == s.steps
    finally:
        s._run.clear()
    got = {"decks": [deck(1, "Warm Up")], "cross": .5}
    time.sleep(.1)
    s.nudge.clear()
    s.saw(got, 1.0)
    assert s.nudge.is_set() and s.decks == got["decks"]
    s.nudge.clear()
    s.saw({**got, "decks": [dict(got["decks"][0])]}, 1.04)
    assert not s.nudge.is_set()  # nothing new, no need to hurry
