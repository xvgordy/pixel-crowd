"""The list panel, from the places its parts really had on 30 December 2026 with SoundCloud's Likes open."""
import numpy as np

from crowd.browse import GAP, Browser, fill, heading, shape, sheet, tidy_bpm, tidy_key, visible
from crowd.screen import Node
from test_library import lib

COLS = [("Attribute", 264, 30), ("#", 324, 60), ("Preview", 384, 200), ("Artwork", 584, 80), ("Track Title", 664, 128), ("Artist", 792, 128), ("Key", 920, 128), ("Album", 1048, 128), ("Genre", 1176, 128), ("BPM", 1304, 80), ("Rating", 1384, 90)]


def nodes(scroll=0, count=450):
    g = lambda x, y, w, h, t="": Node("AXGroup", x, y, w, h, t, t)
    out = [g(0, 818, 1470, 23), g(315, 818, 755, 23), g(0, 592, 1470, 221), g(2, 592, 257, 221)] + [g(37, 631 + 16 * i, 210, 16) for i in range(10)] + [g(0, 592, 1470, 221, "rekordbox"), g(264, 592, 1206, 221), g(264, 592, 1181, 221), g(264, 592, 1181, 26), Node("AXTextArea", 1246, 596, 149, 18, ""), g(264, 618, 1181, 195), g(264, 618, 1546, 16)]
    out += [g(x, 618, w, 16, t) for t, x, w in COLS]
    out += [g(264, 634, 1181, 179), g(264, 634, 1169, 167), g(264, 634 - scroll, 1546, count * 16)]
    for i in range(12):
        y = 634 - scroll % 16 + i * 16
        out += [g(264, y, 1546, 16), g(264, y, 1546, 16), g(384, y, 200, 16), g(584, y, 80, 16)]
    return out


def test_shape():
    s = shape(nodes())
    assert (s["row"], s["count"], s["y0"], s["top"], s["bottom"]) == (16, 450, 634, 634, 801) and s["cols"]["title"] == (664, 128) and s["cols"]["bpm"] == (1304, 80)
    assert visible(s) == list(range(10)) and visible(shape(nodes(40)))[0] == 3 and shape(nodes(16, 3))["count"] == 3
    assert shape([]) is None


def test_small_words():
    assert heading("Likes (450 Tracks)") == ("Likes", 450) and heading("Collection (2,173 Tracks)") == ("Collection", 2173) and heading("My set") == ("My set", 0)
    assert tidy_key("8A") == "8A" and tidy_key("18") == "1B" and tidy_key("12 a") == "12A" and tidy_key("Dance") == "" and tidy_bpm("145.00") == 145 and tidy_bpm("14500") == 145 and tidy_bpm("x") == 0


def fake(rows, pick):
    """A window drawn as plain blocks, twice as fine as the points, with one blue row."""
    im = np.zeros((841 * 2, 1470 * 2, 3), np.uint8) + 20
    for i in range(10):
        y = (634 + i * 16) * 2
        if i == pick:
            im[y:y + 32, 264 * 2:] = (40, 70, 110)
        im[y + 8:y + 24, 670 * 2:(670 + 10 * (len(rows[i][0]) % 9)) * 2] = 230
    return im


class RB:
    _size = (1470, 841)
    scroll = 0

    def scan(self):
        return nodes(self.scroll)

    def app(self):
        return type("A", (), {"processIdentifier": lambda s: 1})()


def test_follows_the_list_and_the_knob(tmp_path):
    rows = [("NERO - Promises (STA", "STAR SEED"), ("Take You To Parad", "Scott Ste"), ("Get a Gr1p", "CRUCAST")] + [(f"Song {i}", "x") for i in range(7)]
    state = {"pick": 1, "reads": 0}

    def look(pid, size):
        return fake(rows, state["pick"]), 2.0

    def read(img):
        state["reads"] += 1
        if img.shape[0] < 170:
            return [("Likes (450 Tracks)", 5, 5, 200, 30)]
        out = []
        for i, (t, a) in enumerate(rows):
            out += [(t, GAP + 4, i * 32 + 6, 150, 20), (a, GAP * 2 + 260, i * 32 + 6, 80, 20)]
        return out
    b = Browser(RB(), lib(tmp_path), look, read)
    assert b.step()
    s = b.snapshot()
    assert (s["name"], s["count"], s["pick"], s["from"], s["to"], len(s["rows"])) == ("Likes", 450, 1, 0, 9, 10)
    assert s["rows"][1]["id"] == "1" and s["rows"][1]["title"] == "Take You To Paradise" and s["rows"][2]["id"] == "3" and s["rows"][0]["id"] == "" and s["rows"][0]["title"] == "NERO - Promises (STA"
    state["pick"] = 4
    assert b.step() and b.snapshot()["pick"] == 4 and state["reads"] == 2 and not b.step()  # turning the knob costs no new reading


def test_columns_stay_apart():
    s = shape(nodes())
    page, where = sheet(np.zeros((1682, 2940, 3), np.uint8), 2.0, s, [0, 1], ["title", "artist"])
    assert page.shape[0] == 64 and where[1][1] - where[0][2] == GAP
    assert fill([("b", where[0][1] + 60, 40, 20, 18), ("a", where[0][1] + 4, 40, 20, 18), ("z", where[1][1] + 4, 5, 20, 18)], where, 32, [7, 8]) == {8: {"title": "a b"}, 7: {"artist": "z"}}


def test_the_highlight_never_waits_for_the_words(tmp_path):
    """Reading words takes a third of a second. The highlighted row has to be known before that, and the window is not searched each time."""
    rows = [(f"Song {i}", "x") for i in range(10)]
    state = {"pick": 1, "reads": 0, "scans": 0, "at": 0}

    class Fast(RB):
        def scan(self):
            state["scans"] += 1
            return super().scan()

        def place(self, ref):
            s = shape(super().scan())
            return 0, s["y0"], s["wide"], s["tall"]

    def read(img):
        state["reads"] += 1
        return [("Likes (450 Tracks)", 5, 5, 200, 30)] if img.shape[0] < 170 else [(t, GAP + 4, i * 32 + 6, 150, 20) for i, (t, _) in enumerate(rows)]
    base = Fast.scan

    def with_ref(self):
        out = base(self)
        for n in out:
            n.ref = 1
        return out
    Fast.scan = with_ref
    b = Browser(Fast(), lib(tmp_path), lambda pid, size: (fake(rows, state["pick"]), 2.0), read)
    assert b.step(later=True) and b.snapshot()["pick"] == 1 and b.snapshot()["rows"] == [] and state["reads"] == 0
    for i in range(2, 8):
        state["pick"] = i
        assert b.step(later=True) and b.snapshot()["pick"] == i
    assert state["reads"] == 0 and state["scans"] == 1 and b.waiting.is_set()
    assert b.words_waiting() and b.snapshot()["name"] == "Likes" and len(b.snapshot()["rows"]) == 10 and b.snapshot()["pick"] == 7 and not b.words_waiting()
