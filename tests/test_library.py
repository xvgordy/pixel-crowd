from crowd.library import Library, fold

SONGS = [dict(id=str(i), title=t, artist=a, bpm=b, key=k, genre=g, tag=g, secs=200, plays=p, stars=0, added="2026-12-01", **{"from": "file"}, art="", wave="") for i, (t, a, b, k, g, p) in enumerate([
    ("Paradise", "Kid Babylon", 138, "1A", "dubstep", 2), ("Take You To Paradise", "Scott Steer", 128, "5A", "house", 0), ("Pattys", "Crucast", 174, "9A", "drum and bass", 2), ("Get a Grip", "Crucast", 175, "11A", "drum and bass", 0),
    ("Warm Up", "Nobody", 126, "8A", "house", 9), ("Sunset", "Nobody", 125, "8A", "melodic house", 1), ("Clash", "Nobody", 126, "2A", "house", 5), ("Slow Burn", "Someone", 87, "9A", "hip hop", 0), ("Café del Mar", "Énergie", 127, "8B", "house", 0)])]
DATA = {"songs": SONGS, "lists": [{"id": "p", "name": "Next Party", "songs": ["2", "0"]}], "nights": [{"name": "x", "songs": ["4", "1", "4"]}]}


def lib(tmp_path):
    x = Library(lambda: {k: list(v) for k, v in DATA.items()}, tmp_path)
    x.load(True)
    return x


def test_search(tmp_path):
    x = lib(tmp_path)
    ids = lambda *a, **k: [s["id"] for s in x.search(*a, **k)]
    assert ids("paradise") == ["0", "1"] and ids("crucast grip") == ["3"] and ids("cafe energie") == ["8"] and ids("house 125-127") == ["4", "6", "5", "8"] and ids("", playlist="p") == ["2", "0"] and ids("zzz") == []


def test_what_a_deck_shows(tmp_path):
    x = lib(tmp_path)
    assert x.match("PARADISE", "KID BABYLON")["id"] == "0" and x.match("Take You To Par")["id"] == "1" and x.match("Not here") is None and x.match("") is None


def test_words_that_find_one_song(tmp_path):
    x = lib(tmp_path)
    assert x.words_to_find(SONGS[1]) == ("Take You To Paradise", 1) and x.words_to_find(SONGS[0]) == ("Paradise Kid Babylon", 1)


def test_next_songs_mix_well(tmp_path):
    x = lib(tmp_path)
    got = x.next_songs(SONGS[4], {"house": .9, "melodic house": .5})
    ids = [s["id"] for s in got]
    assert ids[0] in ("8", "1", "5") and "2" not in ids and "6" != ids[0] and all(s["why"] for s in got[:2])
    assert x.next_songs(SONGS[4], want="melodic house")[0]["id"] == "5" and "4" not in ids
    assert not {s["id"] for s in x.next_songs(SONGS[4], played=["8", "1"])} & {"8", "1"}
    assert "you have mixed these before" in str(x.next_songs(SONGS[4]))
    assert x.next_songs(SONGS[2])[0]["id"] in ("3", "7")  # 87 is half of 174


def test_pictures_stay_inside_the_library(tmp_path):
    x = lib(tmp_path)
    x.by_id["0"] = {**SONGS[0], "art": "/../../secret.jpg", "wave": "../../x"}
    (tmp_path.parent / "secret.jpg").write_bytes(b"x")
    assert x.art("0") == "" and x.wave("0")["h"] == [] and x.art("nope") == ""


def test_fold():
    assert fold("Fisher (OZ) – Losing It!") == "fisher oz losing it"
