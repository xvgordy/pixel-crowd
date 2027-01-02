import base64
import json

from crowd.album import Album
from crowd.lasers import COLOURS, Lasers, tidy

S = {"title": "A", "artist": "B"}


def test_only_real_shows():
    assert tidy(None) is None and tidy([]) is None
    d = tidy({})
    assert d == {"figs": ["own"], "colours": ["green"], "speed": 1.0, "beams": 7, "seed": 0, "text": ""}
    x = tidy({"figs": ["fan", "fan", "bomb", 5, "rain"], "colours": ["red", "#fff", "blue", "pink", "gold"], "speed": 99, "beams": "x", "seed": float("nan"), "text": "hello <b>world & more"})
    assert x["figs"] == ["fan", "rain"] and x["colours"] == ["red", "blue", "pink"] and x["speed"] == 2 and x["beams"] == 7 and x["seed"] == 0 and x["text"] == "HELLO BWORLD" and len(COLOURS) == 11


def test_kept_for_the_song(tmp_path):
    p = tmp_path / "l.json"
    a = Lasers(p)
    a.put(S, 0, {"figs": ["rain"]})
    a.put(S, 2, {"text": "one"})
    assert set(Lasers(p).of({"title": " a", "artist": "b "})) == {"0", "2"} and a.of({"title": "C"}) == {}
    assert set(a.put(S, 0, None)) == {"2"} and a.put(S, 2, None) == {} and json.loads(p.read_text()) == {}
    for broken in ("x", "[]", '{"a|b": 5}', '{"a|b": {"0": 7, "x": {}}}'):
        p.write_text(broken)
        assert Lasers(p).of(S) == {}


def test_the_best_three_pictures(tmp_path):
    a = Album(tmp_path / "photos")
    assert a.add(b"1", "One", 50, 10) and a.add(b"2", "Two", 60, 20) and a.add(b"3", "Three", 70, 30)
    assert not a.add(b"4", "Four", 40, 40) and a.add(b"5", "Five", 65, 50) and not a.add(b"6", "Three", 69, 60) and a.add(b"7", "Three", 90, 70)
    got = a.pictures("now")
    assert [x["title"] for x in got] == ["Three", "Five", "Two"] and base64.b64decode(got[0]["src"].split(",")[1]) == b"7"
    a.close("20270101")
    assert a.pictures("now") == [] and len(a.pictures("20270101")) == 3 and a.pictures("../x") == []
    a.forget("../..")
    a.forget("20270101")
    assert a.pictures("20270101") == [] and tmp_path.exists()
