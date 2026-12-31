"""The crowd should react the way a real one would, and be able to say why."""
import pytest

from crowd.people import MOMENTS, PEOPLE
from crowd.room import VENUES, Room

GROOVE = {"section": "groove", "energy": .7, "bpm": 126}


def run(room, secs, ear=GROOVE, decks=None, moments=()):
    for i in range(int(secs * 10)):
        room.step(.1, ear, list(moments) if i == 0 else [], decks or {})
    return room


def test_everyone_has_lines_for_every_moment_and_nobody_repeats():
    seen = []
    for p in PEOPLE:
        assert set(p["says"]) == set(MOMENTS), p["id"]
        for m, lines in p["says"].items():
            assert len(lines) >= 3 and all(0 < len(x) <= 45 for x in lines), (p["id"], m)
            seen += lines
    assert len(seen) - len(set(seen)) <= 2, [x for x in seen if seen.count(x) > 1]


def test_the_right_music_in_the_right_place():
    good, bad = Room("warehouse", 1), Room("warehouse", 1)
    good.new_song({"title": "A", "genre": "techno", "bpm": 135}), bad.new_song({"title": "B", "genre": "lofi", "bpm": 80})
    run(good, 60), run(bad, 60, {**GROOVE, "bpm": 80})
    assert good.hype > bad.hype + 15 and good.fill > bad.fill


def test_a_drop_lifts_the_room_and_a_second_one_less():
    r = run(Room(seed=2), 30)
    a = r.hype
    r.step(.1, GROOVE, [{"kind": "drop", "power": .9}], {})
    first = r.hype - a
    b = r.hype
    r.step(.1, GROOVE, [{"kind": "drop", "power": .9}], {})
    assert first > 8 and 0 < r.hype - b < first and any(e["kind"] == "say" and e["moment"] == "drop" for e in r.events)


def test_the_same_thing_too_long_bores_them():
    r = Room(seed=3)
    r.new_song({"title": "A", "genre": "house", "bpm": 126})
    run(r, 60)
    high = r.hype
    run(r, 240)
    assert r.bored > .5 and r.hype < high and any(e.get("moment") == "bored" for e in r.events)


def test_silence_empties_it():
    r = run(Room(seed=4), 40)
    r.new_song({"title": "A", "genre": "house", "bpm": 126})
    run(r, 30)
    was = r.hype
    run(r, 25, {"section": "silence", "energy": 0, "bpm": 0}, moments=[{"kind": "silence", "power": 1}])
    assert r.hype < was - 20 and any("stopped" in w["text"] for w in r.why)


def test_a_bad_blend_hurts_and_a_good_one_does_not():
    bad, good = Room(seed=5), Room(seed=5)
    run(bad, 30), run(good, 30)
    run(bad, 15, decks={"blend": {"off": 4.0, "keys": ["8A", "2A"], "even": .9}}), run(good, 15, decks={"blend": {"off": .1, "keys": ["8A", "9A"], "even": .9}})
    assert bad.hype < good.hype - 8 and bad.mix < .5 < good.mix and any("apart" in w["text"] for w in bad.why)


def test_playing_a_song_twice_is_noticed():
    r = Room(seed=7)
    for t in ("A", "B", "A"):
        r.new_song({"title": t, "genre": "house", "bpm": 126})
    assert any("already" in w["text"] for w in r.why)


@pytest.mark.parametrize("venue", VENUES)
def test_numbers_stay_sane_everywhere(venue):
    r = Room(venue, 8)
    for i, g in enumerate(["house", "", "dubstep", "lofi"]):
        r.new_song({"title": str(i), "genre": g, "bpm": 120})
        run(r, 40, moments=[{"kind": "drop", "power": 1}])
        assert 0 <= r.hype <= 100 and 0 <= r.fill <= 1 and all(0 <= v <= 100 for v in r.feel.values())
    c = r.recap()
    assert len(c["songs"]) == 4 and c["peak"] >= c["average"] > 0


def test_people_do_not_talk_over_each_other():
    r = run(Room("festival", 9), 300)
    said = [e["t"] for e in r.events if e["kind"] == "say"]
    assert said and all(b - a >= .4 for a, b in zip(said, said[1:]))


def test_nobody_leaves_before_the_first_song():
    r = Room("basement", 1)
    quiet = {"section": "silence", "energy": 0, "bpm": 0, "build": 0}
    for _ in range(600):
        r.step(.5, quiet, [], {})
    assert 33 < r.hype < 42 and all(v > 40 for v in r.feel.values())


def test_nobody_asks_for_songs_or_wants_hip_hop():
    assert all("hip hop" not in p["likes"] for p in PEOPLE) and all("hip hop" not in v["likes"] for v in VENUES.values())
    r = Room("warehouse", 1)
    r.new_song({"title": "a", "genre": "house", "bpm": 126})
    run(r, 700)
    assert not any(e["kind"] in ("asks", "granted") or e.get("moment") == "request" for e in r.events)

def test_a_good_blend_is_praised_and_keys_never_matter():
    r = Room("basement", 3)
    r.new_song({"title": "a", "genre": "house", "bpm": 126})
    run(r, 20)
    before = r.hype
    run(r, 14, decks={"blend": {"off": .1, "keys": ["1A", "7B"], "even": .9}})
    run(r, 1)
    said = [e for e in r.events if e["kind"] in ("praise", "clash")]
    assert [e["kind"] for e in said] == ["praise"] and r.hype > before and any("blend" in w["text"] or "melted" in w["text"] for w in r.why)
    assert any(e["kind"] == "say" and e["moment"] == "mix" for e in r.events)
    run(r, 8, decks={"blend": {"off": 6, "keys": ["8A", "8A"], "even": .9}})
    assert any(e["kind"] == "clash" for e in r.events)


def set_(strict, genre, bpm=126, venue="basement", secs=60, ear=GROOVE, first=None, seed=2):
    r = Room(venue, seed)
    r.strict = strict
    if first:
        r.new_song(first)
        run(r, 40, ear)
    r.new_song({"title": "b", "genre": genre, "bpm": bpm})
    run(r, secs, ear)
    return r, [e["kind"] for e in r.events]


def test_without_judgement_they_only_follow_the_song():
    wild, calm = {"section": "drop", "energy": .95, "bpm": 140}, {"section": "breakdown", "energy": .15, "bpm": 140}
    r, kinds = set_(0, "lofi", 80, "warehouse", 400, wild)
    assert r.hype > 85 and "boo" not in kinds and r.bored == 0 and min(r.feel.values()) > 60
    run(r, 25, calm)
    assert r.hype < 45
    run(r, 25, wild)
    assert r.hype > 80
    run(r, 20, wild, {"blend": {"off": 9, "keys": ["1A", "7B"], "even": 1}})
    r.new_song({"title": "b", "genre": "lofi", "bpm": 80})
    r.step(.1, {"section": "silence", "energy": 0, "bpm": 0}, [{"kind": "silence"}], {})
    assert not {"boo", "clash"} & {e["kind"] for e in r.events} and not any(w["by"] < 0 for w in r.why)


def test_the_more_critical_the_more_they_boo():
    first = {"title": "a", "genre": "techno", "bpm": 135}
    ends = []
    for strict in (.1, .5, 1):
        r, kinds = set_(strict, "lofi", 80, "warehouse", 50, first=first)
        ends.append((r.hype, "boo" in kinds))
    assert ends[0][0] > ends[1][0] > ends[2][0] and [b for _, b in ends] == [False, True, True]


def test_a_good_choice_is_cheered():
    r, kinds = set_(.6, "techno", 134, "warehouse", 40, first={"title": "a", "genre": "techno", "bpm": 135})
    assert "cheer" in kinds and "boo" not in kinds and any(e.get("moment") == "cheer" for e in r.events)


def test_a_train_wreck_is_booed_but_not_all_night():
    r, _ = set_(.8, "techno", 134, "warehouse", 40)
    run(r, 60, decks={"blend": {"off": 7, "keys": ["8A", "8A"], "even": 1}})
    assert 1 <= sum(e["kind"] == "boo" for e in r.events) <= 4


def test_a_set_carries_on_after_a_restart():
    import json
    r, _ = set_(.4, "techno", 134, "warehouse", 40)
    q = Room("warehouse")
    q.back(json.loads(json.dumps(r.keep())))
    assert q.recap()["songs"] == r.recap()["songs"] and q.t == r.t and q.hype == r.hype


def _mix(strict, **fit):
    r = Room("basement", 3)
    r.strict = strict
    r.new_song({"title": "a", "genre": "house", "bpm": 126})
    run(r, 30)
    run(r, 14, decks={"blend": {"off": 0, "keys": ["1A", "7B"], "even": .9, **fit}})
    run(r, 2)
    return r, [e["kind"] for e in r.events], " ".join(w["text"] for w in r.why)


def test_beats_that_miss_each_other_are_heard_even_at_the_same_tempo():
    good, gk, gw = _mix(.5, ms=12, bars=0.0)
    ok, _, _ = _mix(.5, ms=12, bars=4.0)
    bad, bk, bw = _mix(.5, ms=140, bars=0.0)
    easy, ek, _ = _mix(0, ms=140, bars=0.0)
    assert "on the phrase" in gw and "boo" not in gk and "boo" in bk and "beats 140 ms apart" in bw and "praise" not in bk and "boo" not in ek
    assert good.hype > ok.hype > bad.hype and good.trust > ok.trust > bad.trust


def test_tension_has_to_be_let_go():
    def night(end, strict=.6):
        r = Room("warehouse", 2)
        r.strict = strict
        r.new_song({"title": "a", "genre": "techno", "bpm": 134})
        run(r, 30)
        for i in range(80):
            r.step(.1, {"section": "build", "energy": .5, "bpm": 134, "build": i / 80}, [], {})
        before = r.hype
        if end == "drop":
            run(r, 6, {"section": "drop", "energy": .95, "bpm": 134}, moments=[{"kind": "drop", "power": .8}])
        else:
            run(r, 6, {"section": "breakdown", "energy": .2, "bpm": 134})
        return r.hype - before, " ".join(w["text"] for w in r.why), r.tense
    up, _, left = night("drop")
    down, why, _ = night("taken away")
    assert up > 10 > 0 > down and "waiting for that drop" in why and left == 0 and "waiting" not in night("taken away", 0)[1]


def test_a_set_with_a_shape_and_trust():
    r = Room("warehouse", 4)
    r.strict = .6
    for i, e in enumerate((.3, .3, .3)):
        r.new_song({"title": str(i), "genre": "techno", "bpm": 134})
        run(r, 60, {"section": "groove", "energy": e, "bpm": 134})
    assert [round(p["felt"], 1) for p in r.played[:2]] == [.3, .3]
    r.new_song({"title": "x", "genre": "hard techno", "bpm": 138})
    run(r, 20, {"section": "drop", "energy": .95, "bpm": 138})
    assert any("nice turn" in w["text"] or "back up" in w["text"] for w in r.why)
    r.trust = .8
    q = Room("warehouse")
    q.back(r.keep())
    assert q.trust == .8


def test_a_break_does_not_count_as_part_of_the_night():
    r = Room("basement", 1)
    r.new_song({"title": "a", "genre": "house", "bpm": 126})
    run(r, 120)
    run(r, 1200, {"section": "silence", "energy": 0, "bpm": 0})
    assert 2 <= r.mins < 2.7 and r.resting and r.recap()["minutes"] == 2 and 110 < r.recap()["songs"][0]["secs"] < 160
    run(r, 60)
    assert not r.resting and 3 <= r.mins < 3.7


def test_the_pit_opens_waits_and_closes_on_the_drop():
    r = Room("warehouse", 3)
    r.new_song({"title": "a", "genre": "techno", "bpm": 134})
    run(r, 20)
    assert r.call("pit", GROOVE)["part"] >= .65 and r.snapshot()["pit"]
    run(r, 40, {"section": "build", "energy": .5, "bpm": 134, "build": .5})
    assert r.snapshot()["pit"]
    r.step(.1, {"section": "drop", "energy": .9, "bpm": 134}, [{"kind": "drop", "power": .8}], {})
    assert not r.snapshot()["pit"] and [e["what"] for e in r.events if e["kind"] == "pit"][-1] == "drop" and any("pit closed" in w["text"] for w in r.why)
    r.call("pit", GROOVE)
    r.call("pit", GROOVE)  # asked again: close it now
    assert [e["what"] for e in r.events if e["kind"] == "pit"][-2:] == ["open", "closed"]
    r.call("pit", GROOVE)
    run(r, 6, {"section": "silence", "energy": 0, "bpm": 0})
    assert not r.snapshot()["pit"] and r.call("pit", {"section": "silence", "energy": 0, "build": 0})["part"] == 0
