import numpy as np

from crowd.score import Score

from test_show import deck, play, show


def song(bpm=128, bars=96):
    """Kicks for 16 bars, quiet for 16, a drop, 32 full bars, quiet for 16, and a second drop."""
    beat, rate = 60 / bpm, 37.5
    n = int(bars * 4 * beat * rate)
    t = np.arange(n) / rate
    bar, ph = t / beat / 4, (t / beat) % 1
    on = (bar < 16) | (bar >= 32) & (bar < 64) | (bar >= 80)
    low = np.where(ph < .25, 1.0, .1) * on
    full = np.where(on, np.where(bar < 16, .55, .9), .3)
    enc = lambda v: "".join(chr(48 + int(min(15, x * 15))) for x in v)
    ms = [int(k * beat * 1000) for k in range(bars * 4)]
    return {"rate": rate, "low": enc(low), "mid": enc(full * .8), "high": enc(full * .6), "beats": ms, "ones": ms[::4], "parts": []}, beat


def test_finds_the_drops_on_the_bar():
    d, beat = song()
    s = Score(d)
    assert [round(a / beat / 4) for a, _ in s.drops] == [32, 80] and all(abs(a / beat / 4 - round(a / beat / 4)) < .01 for a, _ in s.drops) and all(p > .5 for _, p in s.drops)


def test_knows_where_it_is():
    d, beat = song()
    s, bar = Score(d), 4 * beat
    assert s.at(8 * bar)["section"] == "groove" and s.at(22 * bar)["section"] == "breakdown" and s.at(30 * bar)["section"] == "build" and s.at(34 * bar)["section"] == "drop" and s.at(55 * bar)["section"] == "groove"
    assert s.at(31.5 * bar)["build"] > s.at(29 * bar)["build"] > 0 and s.at(40 * bar)["energy"] > .8 > .45 > s.at(24 * bar)["energy"]
    assert abs(s.at(10 * bar + beat * .5)["phase"] - .5) < .03 and abs(s.at(0)["bpm"] - 128) < .2


def test_the_crowd_follows_it_without_hearing_anything(tmp_path):
    s = show(tmp_path)
    d, beat = song(126)
    s.library.detail = lambda i: d
    import crowd.show as m
    now = [1000.0]
    real, m.time.monotonic = m.time.monotonic, lambda: now[0]
    try:
        start = 30 * 4 * beat
        for i in range(120):
            now[0] += .1
            s.saw({"decks": [{**deck(1, "Warm Up"), "gone": round(start + i * .1, 1), "own": 126.0}], "cross": .5}, now[0])
            s._learn()
            s.step(.1)
        assert s.exact and s.now["bpm"] == 126 and s.now["section"] == "drop" and any(e["kind"] == "drop" for e in s.room.events) and s.sound.kind == ""
    finally:
        m.time.monotonic = real


def test_drops_sit_where_rekordbox_marks_the_chorus():
    d, beat = song()
    bar = 4 * beat
    s = Score({**d, "parts": [[0, "Intro"], [16 * bar, "Down"], [24 * bar, "Up"], [32 * bar, "Chorus"], [64 * bar, "Down"], [80 * bar, "Chorus"]]})
    assert [round(a / bar, 2) for a, _ in s.drops] == [32, 80] and s.leads[0] > 7 * bar > s.leads[1] and s.at(25 * bar)["build"] > 0 and abs(s.bars_in(28 * bar) - 4) < .01 and s.beats_in(10 * bar + 2.5 * beat)[1] == 2


def _two(tmp_path, late=0.0, bars=0):
    """Two decks at 126, the second one `late` seconds and `bars` bars off."""
    import crowd.show as m
    s = show(tmp_path)
    d, beat = song(126)
    s.library.detail = lambda i: d
    now, real = [1000.0], m.time.monotonic
    m.time.monotonic = lambda: now[0]
    try:
        for i in range(260):
            now[0] += .05
            at = 26 * 4 * beat + i * .05
            s.saw({"decks": [{**deck(1, "Warm Up"), "gone": int(at * 10) / 10, "own": 126.0, "bpm": 126.0}, {**deck(2, "Sunset"), "gone": int((at + late + bars * 4 * beat) * 10) / 10, "own": 126.0, "bpm": 126.0}], "cross": .5}, now[0])
            s._learn()
            s.step(.05)
    finally:
        m.time.monotonic = real
    return s


def test_hears_whether_beats_and_phrases_line_up(tmp_path):
    a, b, c = _two(tmp_path / "a"), _two(tmp_path / "b", .12), _two(tmp_path / "c", 0, 4)
    assert abs(a.fit()["ms"]) < 30 and abs(a.fit()["bars"]) < .3
    assert 90 < b.fit()["ms"] < 150 and 3.6 < abs(c.fit()["bars"]) <= 4
    assert any(e.get("how") == "double" for e in a.room.events) and not any(e.get("how") == "double" for e in c.room.events)


def test_the_whole_way_from_a_knob_to_the_crowd(tmp_path):
    """Bass cut in rekordbox's own window: less bass, tension, and a drop when it comes back, in a stretch where the song itself does nothing."""
    import crowd.show as m
    s = show(tmp_path)
    d, beat = song(126)
    s.library.detail = lambda i: d
    now, real = [1000.0], m.time.monotonic
    m.time.monotonic = lambda: now[0]
    seen = {}
    try:
        for i in range(700):
            now[0] += .05
            at = 40 * 4 * beat + i * .05
            low = -26.0 if 100 < i < 340 else 0.0
            s.saw({"decks": [{**deck(1, "Warm Up"), "gone": int(at * 10) / 10, "own": 126.0, "eq": [["HIGH", 0.0], ["MID", 0.0], ["LOW", low]]}], "cross": .5}, now[0])
            s._learn()
            s.step(.05)
            seen[i] = (s.now["bass"], s.now["section"], s.now["build"], s.now.get("next_drop"))
    finally:
        m.time.monotonic = real
    assert max(seen[i][0] for i in range(60, 95)) > .8 and max(seen[i][0] for i in range(110, 335)) == 0
    assert seen[330][1] == "build" and seen[330][2] > .7
    assert [e.get("how") for e in s.room.events if e["kind"] == "drop"] == ["made"]
    s.list.lights, s.list.lit_at = {"decks": {1: {"looping": True}}, "fx": []}, 1e12
    s.decks[0]["gear"] = {"loop": "1/2"}
    assert s._loop(s.decks[0]) == .5


def test_an_ordinary_blend_is_not_a_handmade_drop(tmp_path):
    """Two songs, the bass handed over half way, the old one faded out: one bass swap, no made drop, whichever song is the main one."""
    import crowd.show as m
    s = show(tmp_path)
    d, beat = song(126)
    s.library.detail = lambda i: d
    now, real = [1000.0], m.time.monotonic
    m.time.monotonic = lambda: now[0]
    lo = lambda v: [["HIGH", 0.0], ["MID", 0.0], ["LOW", v]]
    try:
        for i in range(1400):
            now[0] += .05
            at = 40 * 4 * beat + i * .05
            a = {**deck(1, "Warm Up"), "gone": int(at * 10) / 10, "own": 126.0, "eq": lo(-26.0 if i > 500 else 0.0), "fader": max(0.0, 1 - max(0, i - 800) / 200)}
            b = {**deck(2, "Sunset"), "gone": int(at * 10) / 10, "own": 126.0, "eq": lo(0.0 if i > 500 else -26.0), "fader": min(1.0, max(0, i - 200) / 100), "bpm": 126.0}
            s.saw({"decks": [{**a, "bpm": 126.0}, b], "cross": .5}, now[0])
            s._learn()
            s.step(.05)
    finally:
        m.time.monotonic = real
    kinds = [e["kind"] for e in s.room.events]
    assert [e for e in s.room.events if e["kind"] == "drop" and e.get("how") == "made"] == []
    assert s._main == 2 and "boo" not in kinds
