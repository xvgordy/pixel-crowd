"""Hours of playing: always something new, never too much, and nothing that grows without end."""
import json
import random
import tracemalloc

from crowd.night import SHOW, STORIES, Night, review
from crowd.people import PEOPLE
from crowd.room import Room


def party(hours, strict=.4, seed=1):
    """A whole night of made-up songs, faster than real time."""
    r, n, dice = Room("warehouse", seed), Night(0, seed), random.Random(seed)
    r.strict = strict
    log, t, seen = [], 0.0, 0
    genres = ["techno", "drum and bass", "house", "tech house", "dubstep"]
    k = 0
    while t < hours * 3600:
        r.new_song({"title": f"song {k}", "artist": "x", "genre": dice.choice(genres[: 1 + k % 5]), "bpm": 126 + k % 12, "key": "8A"})
        k += 1
        length = dice.uniform(110, 230)
        s = 0.0
        while s < length:
            f = s / length
            sec = "groove" if f < .3 else "breakdown" if f < .4 else "build" if f < .46 else "drop" if f < .6 else "groove"
            e = {"section": sec, "energy": {"groove": .6, "breakdown": .25, "build": .5, "drop": .95}[sec], "bpm": 128, "build": (f - .4) * 16 if sec == "build" else 0}
            m = [{"kind": "drop", "power": .8}] if .46 <= f < .46 + .5 / length else []
            blend = {"blend": {"off": .2, "keys": ["8A", "1B"], "even": .9}} if s < 14 and k > 1 else {}
            r.step(.5, e, m, blend)
            n.step(.5, r, e)
            if s and int(s) % 47 == 0 and sec == "build":
                r.call("low", e)
            for x in r.events:
                if x["n"] > seen:
                    log.append(x)
            seen = r.events[-1]["n"]
            s += .5
            t += .5
    return r, n, log


def test_five_hours_stay_lively():
    tracemalloc.start()
    r, n, log = party(5)
    size = tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()
    kinds = [e["kind"] for e in log]
    hours = [[e for e in log if h * 3600 <= e["t"] < (h + 1) * 3600] for h in range(5)]
    for h in hours:  # every hour has scenes, goals, cheers and stories or talk
        k = [e["kind"] for e in h]
        assert k.count("scene") >= 15 and k.count("goal") >= 3 and k.count("cheer") >= 5 and k.count("say") >= 60, {x: k.count(x) for x in set(k)}
    assert kinds.count("chapter") >= 7 and len({e["what"] for e in log if e["kind"] == "scene"}) >= 9
    assert n.fans > SHOW[4][2] and kinds.count("unlocked") >= 3 and size < 60_000_000
    says = [e["text"] for e in log if e["kind"] == "say"]
    assert len(set(says)) > 180 and all(a != b for a, b in zip(says, says[1:]))
    assert len(json.dumps(r.recap())) < 200_000


def test_stories_come_in_order_and_once():
    r, n, log = party(4, seed=5)
    for who, steps in STORIES.items():
        texts = [t for _, _, t, _ in steps]
        told = [e["text"] for e in log if e["kind"] == "say" and e["who"] == who and e["text"] in texts]
        assert told == texts[: len(told)] and len(told) >= 2, who
    assert set(STORIES) <= {p["id"] for p in PEOPLE}


def test_easy_nights_have_no_boos():
    _, _, log = party(1.5, strict=0)
    assert not [e for e in log if e["kind"] in ("boo", "clash")] and [e for e in log if e["kind"] == "cheer"]


def test_review_reads_well():
    r, n, _ = party(.6)
    t = review(r.recap(), int(n.won), len(n.done))
    assert t[0].isupper() and "None" not in t and 40 < len(t) < 420


def test_goals_are_kept_small():
    r, n, _ = party(1)
    s = n.snapshot(r)
    assert len(s["goals"]) <= 3 and all(0 <= g["far"] < 1 for g in s["goals"]) and "m" not in s["goals"][0]
    m = Night()
    m.back(json.loads(json.dumps(n.keep())))
    assert m.done == n.done
