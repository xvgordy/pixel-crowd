"""The whole party, with a made-up rekordbox and made-up music."""
import json
import time

import numpy as np
import pytest

from crowd import synth
from crowd.brain import EARS, WORDS, Brain, BrainProblem, tidy, wav
from crowd.people import PEOPLE
from crowd.places import PlaceProblem, Sky, find
from crowd.show import Show, blend, on_air
from test_library import lib


def deck(no, title="", bpm=126.0, key="8A", gone=0.0, fader=1.0, artist="Nobody"):
    return {"no": no, "loaded": bool(title), "title": title, "artist": artist if title else "", "bpm": bpm if title else 0, "key": key if title else "", "gone": gone if title else None, "left": 100, "fader": fader}


def show(tmp_path):
    return Show(lib(tmp_path), rb=object())


def play(s, one, two=None, cross=.5, secs=3.0, t0=100.0, at=0.0):
    for i in range(int(secs * 5)):
        ds = [{**one, "gone": at + i * .2}] + ([{**two, "gone": at + i * .2 if two.get("go", True) else 0.0}] if two else [])
        s.saw({"decks": ds, "cross": cross}, t0 + i * .2)
    return t0 + secs


def test_what_the_room_hears():
    ds = [deck(1, "A"), deck(2, "B")]
    assert on_air(ds, .5, {1, 2}) == {1: 1.0, 2: 1.0} and on_air(ds, 0, {1, 2}) == {1: 1.0, 2: 0.0} and on_air(ds, 1, {1, 2}) == {1: 0.0, 2: 1.0} and on_air(ds, .5, {1}) == {1: 1.0, 2: 0.0}
    assert blend(ds, {1: 1.0, 2: 0.0}) is None and blend([deck(1, "A", 128), deck(2, "B", 64)], {1: 1, 2: 1})["off"] == 0 and blend([deck(1, "A", 128), deck(2, "B", 124)], {1: 1, 2: 1})["off"] > 3


def test_knows_the_song_and_when_it_changes(tmp_path):
    s = show(tmp_path)
    t = play(s, deck(1, "Warm Up"), deck(2, "Sunset", 125) | {"go": False})
    assert s.playing == {1} and s.room.song["title"] == "Warm Up" and s.room.song["genre"] == "house" and s.ear.hint == 126
    t = play(s, deck(1, "Warm Up"), deck(2, "Sunset", 125), cross=.5, t0=t, at=5)
    assert s.room.song["title"] == "Warm Up" and s.playing == {1, 2}
    play(s, deck(1, "Warm Up"), deck(2, "Sunset", 125), cross=.95, t0=t, at=9)
    assert s.room.song["title"] == "Sunset" and [p["title"] for p in s.room.played] == ["Warm Up", "Sunset"]


def test_a_paused_deck_is_not_playing(tmp_path):
    s = show(tmp_path)
    t = play(s, deck(1, "Warm Up"))
    for i in range(10):
        s.saw({"decks": [deck(1, "Warm Up", gone=2.8)], "cross": .5}, t + i * .2)
    assert s.playing == set()


def test_the_crowd_goes_off_at_a_real_drop(tmp_path):
    s = show(tmp_path)
    s.sound.kind = "practice"
    play(s, deck(1, "Warm Up"))
    x = synth.song(126)
    before = after = None
    for i in range(0, len(x), 2205):
        s.sound.take(x[i:i + 2205], 44100)
        s.step(.05)
        if before is None and s.now["section"] == "build":
            before = s.room.hype
        if any(e["kind"] == "drop" for e in s.room.events) and after is None:
            after = s.room.hype
    assert before is not None and after is not None and after > before and len(s.sound.recent(8)) == 128000


def test_calls_work_at_the_right_moment(tmp_path):
    s = show(tmp_path)
    s.room.hype = 70
    build = {"section": "build", "build": .7, "energy": .6}
    assert s.room.call("low", build)["part"] > .7
    s.room.t += 60
    assert s.room.call("low", {**build, "section": "groove", "build": 0})["part"] < .5
    with pytest.raises(ValueError):
        s.room.call("nope", build)


GOOD = {"genre": "Tech House", "energy": 8, "mood": "driving", "vocals": True, "sounds": "rolling bass", "lines": [{"who": "rail", "text": "that bass is rolling"}, {"who": "nobody", "text": "hi there"}, {"who": "dad", "text": "visit http://x.y"}, {"who": "purist", "text": "x" * 90}]}


def test_the_ai_answer_is_checked():
    got = tidy(GOOD, {p["id"] for p in PEOPLE})
    assert got["genre"] == "tech house" and got["lines"] == [{"who": "rail", "text": "that bass is rolling"}] and got["energy"] == 8
    assert tidy({"energy": "loud", "lines": "no"}, set()) == {"genre": "", "energy": 5, "mood": "", "sounds": "", "vocals": False, "lines": []}


def test_the_ai_hears_the_music_and_falls_back():
    asked = []

    def fetch(model, messages, tokens, heat):
        asked.append((model, messages[0]["content"]))
        if model == EARS and isinstance(messages[0]["content"], list) and messages[0]["content"][0]["type"] == "audio_url":
            raise BrainProblem("no", True, 422)
        return "Sure!\n```json\n" + json.dumps(GOOD) + "\n```"
    b = Brain(lambda: "k", fetch)
    some = [{**p, "feel": 50} for p in PEOPLE[:3]]
    sound = np.random.default_rng(1).standard_normal(16000 * 10).astype(np.float32) * .1
    got = b.listen(sound, {"place": "Basement", "about": ""}, some)
    assert got["heard"] and got["genre"] == "tech house" and [m for m, _ in asked] == [EARS, EARS] and asked[1][1][0]["type"] == "input_audio"

    def busy(model, messages, tokens, heat):
        if model == EARS:
            raise BrainProblem("busy", True, 429)
        return json.dumps(GOOD)
    b = Brain(lambda: "k", busy)
    got = b.listen(sound, {"place": "Basement", "about": ""}, some)
    assert not got["heard"] and got["genre"] == "" and got["lines"] and b.used == WORDS


def test_a_wrong_key_says_so():
    def fetch(*a):
        raise BrainProblem("NVIDIA did not accept the key. Check it and paste it again.", code=401)
    assert "did not accept" in Brain(lambda: "k", fetch).test()


def test_wav_is_real():
    assert wav(np.zeros(1600, np.float32))[:4] == b"RIFF" and len(wav(np.zeros(1600, np.float32))) == 44 + 3200


def test_cities():
    got = {"results": [{"name": "Portland", "admin1": "Maine", "country": "United States", "latitude": 40.6, "longitude": -73.7, "timezone": "America/New_York"},
                       {"name": "Portland", "admin1": "Oregon", "country": "United States", "latitude": 33.8, "longitude": -118.2, "timezone": "America/Los_Angeles"}]}
    assert find("Portland, Oregon", lambda u: got)[0]["zone"] == "America/Los_Angeles"
    with pytest.raises(PlaceProblem):
        find("Nowhereville", lambda u: {})
    sky = Sky(lambda u: {"current": {"temperature_2m": 14, "weather_code": 63, "cloud_cover": 90}, "daily": {"sunrise": ["2026-12-30T06:58"], "sunset": ["2026-12-30T16:52"]}})
    sky.set(find("Portland, Oregon", lambda u: got)[0])
    sky.fresh()
    s = sky.snapshot()
    assert s["city"] == "Portland" and s["rain"] == .6 and round(s["down"], 2) == 16.87 and 0 <= s["hour"] < 24


def test_no_city_is_fine():
    assert Sky().snapshot()["city"] == "" and time.time()


def test_it_listens_again_by_itself(tmp_path):
    s = show(tmp_path)
    began = []
    s.sound.start = lambda k: began.append(k) or setattr(s.sound, "kind", k)
    s.keep_listening(100)
    assert not began
    s.want_sound = "rekordbox"
    s.keep_listening(100)
    s.sound.last, s.playing = 104, {1}
    s.keep_listening(108)
    assert began == ["rekordbox"]
    s.keep_listening(120)  # a deck plays but nothing has been heard for a while
    assert began == ["rekordbox"] * 2


def test_the_window_only_gets_what_it_needs(tmp_path):
    from crowd.api import PUBLIC, Api, make_bridge
    from crowd.secrets import MemorySecrets
    a = Api(tmp_path / "d", MemorySecrets(), show(tmp_path / "l"))
    a.show.rb = type("RB", (), {"allowed": lambda s, ask=False: True, "load": lambda s, *x: got.append(x), "app": lambda s: 1})()
    got = []
    b = make_bridge(a)
    assert {n for n in dir(b) if not n.startswith("_")} == set(PUBLIC)
    st = b.state(0)
    assert st["ok"] and st["data"]["room"]["venue"] == "basement" and st["data"]["events"]
    a.show.playing = {1}
    assert b.load("4", 1)["data"]["ask"] and not got
    assert b.load("4", 1, True)["data"]["loaded"] and got[0][0] == "Warm Up" and b.load("4", 2)["data"]["loaded"]
    assert not b.load("nope", 1)["ok"] and not b.load("4", 3)["ok"] and not b.key_set("has space")["ok"]
    assert b.next_up("up", "anything")["ok"] and b.venue_set("beach")["ok"] and not b.venue_set("moon")["ok"] and a.settings["venue"] == "beach"
    assert "nvidia" not in (tmp_path / "d" / "settings.json").read_text()


def test_a_wrong_key_is_not_kept(tmp_path):
    from crowd.api import Api
    from crowd.secrets import MemorySecrets
    def no(*x):
        raise BrainProblem("NVIDIA did not accept the key. Check it and paste it again.", code=401)
    a = Api(tmp_path / "d", MemorySecrets(), show(tmp_path / "l"))
    a.show.brain = Brain(lambda: a.secrets.get("nvidia_key"), no)
    assert not a.key_set("bad")["ok"] and not a.secrets.is_set("nvidia_key")


def test_the_place_in_the_song_is_exact(tmp_path):
    """Two decks with clocks that only show tenths, asked at uneven moments: both must be right to a few thousandths."""
    import random
    r, s = random.Random(3), show(tmp_path)
    true = {1: (31.237, 1.0), 2: (12.081, .9712)}
    look = lambda no, t: int((true[no][0] + (t - 100) * true[no][1]) * 10) / 10
    t, full = 100.0, 0.0
    worst = 0
    while t < 112:
        if t - full > .2:
            full = t
            s.saw({"decks": [{**deck(n, f"Song {n}", 126 * true[n][1]), "own": 126.0, "gone": look(n, t)} for n in (1, 2)], "cross": .5}, t)
        else:
            s.tick([(n, look(n, t)) for n in (1, 2)], t)
        if t > 106:
            e = {n: s.clock[n]["at"] - (true[n][0] + (t - 100) * true[n][1]) for n in (1, 2)}
            worst = max(worst, abs(e[1] - e[2]), abs(e[1]))
        t += r.uniform(.026, .04)
    assert worst < .025 and s.playing == {1, 2}
    for i in range(20):
        s.tick([(1, 43.2), (2, 23.7)], t + i * .033)
    assert not s.playing and not s.clock[1]["on"]

def test_moves_in_rekordbox_show_at_once(tmp_path):
    s = show(tmp_path)
    t = play(s, deck(1, "Warm Up"), deck(2, "Sunset", 125))
    s.levels({"cross": .5, "faders": {1: 1.0, 2: 1.0}, "eq": {1: [], 2: []}}, t)
    s.nudge.clear()
    s.levels({"cross": .5, "faders": {1: 1.0, 2: 1.0}, "eq": {1: [], 2: []}}, t)
    assert not s.nudge.is_set()
    s.levels({"cross": .5, "faders": {1: .2, 2: 1.0}, "eq": {1: [["LOW", -26.0]], 2: []}}, t)
    assert s.nudge.is_set() and s.air[1] == .2 and s.eq[1]["low"] == 0
    s.nudge.clear()
    s.levels({"cross": .5, "faders": {1: .2, 2: 1.0}, "eq": {}}, t)  # a quick look without the knobs
    assert not s.nudge.is_set() and s.eq[1]["low"] == 0 and s._turned_at == t


def test_a_busy_moment_is_not_a_stop(tmp_path):
    s = show(tmp_path)
    t = play(s, deck(1, "Warm Up"))
    at = 2.8
    for i in range(100):  # looked at a hundred times a second, the clock moving every tenth
        t += .01
        s.tick([(1, round(at + int(i / 10) * .1, 1))], t)
    assert s.playing == {1}
    s.tick([(1, 3.7)], t + .35)  # the Mac was busy for a third of a second
    assert s.playing == {1}
    for i in range(40):
        s.tick([(1, 3.7)], t + .36 + i * .01)
    assert s.playing == set()
