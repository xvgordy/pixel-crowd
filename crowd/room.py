"""The room: how the crowd feels, second by second, and why.

It moves with what is really heard and what the decks really do. Nothing here is random except who speaks and which line they pick.
"""

from __future__ import annotations

import random
from collections import deque

from datetime import datetime, timedelta

from .music import TYPICAL, closeness, key_match, tempo_match
from .people import BOO, CHEER, LEGS, MIX, PEOPLE, REST, SPOT

VENUES = {  # what each place likes, how many people fit, and how forgiving they are
    "basement": {"name": "Basement", "likes": {"techno": .9, "house": .7, "uk garage": .8, "drum and bass": .8, "tech house": .7, "dubstep": .6}, "holds": 90, "calm": .5},
    "warehouse": {"name": "Warehouse", "likes": {"techno": 1, "hard techno": 1, "drum and bass": .8, "trance": .7, "hardstyle": .6, "tech house": .6}, "holds": 220, "calm": .45},
    "beach": {"name": "Beach bonfire", "likes": {"melodic house": 1, "afro house": 1, "reggaeton": .8, "disco": .7, "house": .7, "uk garage": .5, "lofi": .6}, "holds": 120, "calm": .8},
    "rooftop": {"name": "Rooftop", "likes": {"house": 1, "disco": .9, "melodic house": .8, "tech house": .7, "afro house": .8}, "holds": 110, "calm": .7},
    "festival": {"name": "Main stage", "likes": {"dubstep": .9, "drum and bass": .9, "trap": .8, "pop remix": .8, "hardstyle": .8, "tech house": .7, "trance": .7}, "holds": 300, "calm": .3},
    "house-party": {"name": "House party", "likes": {"pop remix": 1, "house": .8, "dubstep": .6, "drum and bass": .6, "trap": .7, "reggaeton": .8, "rock": .5}, "holds": 70, "calm": .5},
    "ski-lodge": {"name": "Ski lodge", "likes": {"pop remix": .8, "disco": .8, "house": .8, "drum and bass": .6, "rock": .6, "hardstyle": .5}, "holds": 100, "calm": .6},
    "pool": {"name": "Pool party", "likes": {"tech house": 1, "house": .9, "reggaeton": .8, "afro house": .8, "disco": .7}, "holds": 130, "calm": .55},
    "rave": {"name": "Forest rave", "likes": {"drum and bass": 1, "trance": .9, "dubstep": .9, "hard techno": .7, "techno": .7, "hardstyle": .6}, "holds": 180, "calm": .5},
    "club": {"name": "Nightclub", "likes": {"tech house": 1, "house": .9, "techno": .7, "pop remix": .7, "afro house": .7, "reggaeton": .7}, "holds": 150, "calm": .4},
    "desert": {"name": "Desert gathering", "likes": {"melodic house": 1, "afro house": .9, "techno": .7, "house": .7, "trance": .6, "dubstep": .5}, "holds": 200, "calm": .75},
    "arcade": {"name": "Arcade", "likes": {"dubstep": .9, "drum and bass": .9, "uk garage": .8, "pop remix": .7, "house": .7, "hardstyle": .6}, "holds": 100, "calm": .55},
    "space": {"name": "Space station", "likes": {"trance": 1, "techno": .9, "melodic house": .9, "drum and bass": .7, "house": .6}, "holds": 120, "calm": .65},
    "boat": {"name": "Boat party", "likes": {"house": 1, "disco": .9, "tech house": .8, "afro house": .8, "reggaeton": .8, "uk garage": .6}, "holds": 110, "calm": .65},
    "villa": {"name": "Villa terrace", "likes": {"melodic house": 1, "house": .95, "afro house": .95, "disco": .85, "tech house": .6, "lofi": .6, "reggaeton": .6}, "holds": 100, "calm": .75},
    "haunted": {"name": "Haunted mansion", "likes": {"dubstep": 1, "techno": .9, "drum and bass": .8, "trap": .7, "hard techno": .7, "house": .5}, "holds": 130, "calm": .5},
    "nye": {"name": "New Year's Eve", "likes": {"pop remix": 1, "house": 1, "disco": .9, "tech house": .7, "drum and bass": .7, "dubstep": .6}, "holds": 160, "calm": .55},
}


class Room:
    def __init__(self, venue: str = "basement", seed: int | None = None):
        self.dice = random.Random(seed)
        self.t = 0.0
        self.hype = 35.0  # 0 to 100: how the floor feels
        self.fill = .35  # how much of the room is on the floor
        self.bored = 0.0
        self.mix = 1.0  # how well the last blends went
        self.why: deque = deque(maxlen=6)
        self.feel = {p["id"]: 50.0 for p in PEOPLE}
        self.song: dict = {}
        self.song_since = 0.0
        self.last_change = 0.0  # when something last happened in the music
        self.started: float | None = None
        self.rest, self._hushed = 0.0, 0.0  # breaks do not count as part of the night
        self.opened = False  # has there been any music yet
        self.played: list[dict] = []
        self.curve: list[list[float]] = []
        self.best = 0.0
        self.events: deque = deque(maxlen=80)
        self._n = 0
        self._spoke: dict[str, float] = {}
        self._talk = -9.0
        self._lines: deque = deque(maxlen=140)
        self.strict = .4  # how critical they are, from 0 (they only dance) to 1
        self._old: dict = {}
        self._judge_at: float | None = None
        self._booed = self._cheered = -99.0
        self._clash_since: float | None = None
        self._clash_said = -99.0
        self.blended, self._praised, self._melt = 0.0, False, 0.0  # seconds two songs have run well together
        self._fits: list[float] = [0.0, 0.0, 0.0, 0.0]  # seconds measured, beats apart, seconds with phrases known, and lined up
        self.trust = .3  # what good mixing has earned you: they forgive more and follow you further
        self.legs, self._ached, self._breathed = 1.0, -999.0, -999.0  # what is left in them: hours of peaks wear them out
        self.memory = None  # what they remember from other nights
        self.night = (datetime.now() - timedelta(hours=8)).strftime("%Y-%m-%d")  # after midnight it is still the same night
        self._sung, self._part = -999.0, ""
        self.pit: float | None = None  # since when there is a hole in the middle of the floor
        self.tense, self._calmed = 0.0, 0.0  # how wound up they are, waiting for a drop
        self._felt = [0.0, 0.0]
        self.heard: dict = {}  # what the AI heard, when it is on
        self.plan: dict = {}  # what the AI expects of this song, known before it plays
        self._signed = self._opened = ""
        self._pit_at = -999.0
        self.move_to(venue)

    def move_to(self, venue: str) -> None:
        if venue not in VENUES:
            raise ValueError("No such place.")
        self.venue, self.place = venue, VENUES[venue]
        self._emit("venue", venue=venue)

    def taste(self) -> dict[str, float]:
        """How much this room, as it is now, likes each genre: the place counts most, then the people in it."""
        out = dict(self.place["likes"])
        for p in PEOPLE:
            for g in p["likes"]:
                out[g] = out.get(g, .1) + .035
            for g in p["dislikes"]:
                out[g] = out.get(g, .1) - .03
        return {g: round(max(0.0, min(1.0, v)), 2) for g, v in out.items()}

    @property
    def mins(self) -> float:
        return max(0.0, self.t - self.started - self.rest) / 60 if self.started is not None else 0.0

    @property
    def resting(self) -> bool:
        return self._hushed > 30

    def _emit(self, kind: str, **more) -> None:
        self._n += 1
        self.events.append({"n": self._n, "t": round(self.t, 1), "kind": kind, **more})

    def _because(self, delta: float, text: str) -> None:
        if self.why and self.why[-1]["text"] == text:
            self.why[-1]["by"] = round(self.why[-1]["by"] + delta, 1)
            self.why[-1]["t"] = round(self.t, 1)
        else:
            self.why.append({"t": round(self.t, 1), "by": round(delta, 1), "text": text})

    def _push(self, delta: float, text: str) -> None:
        self.hype = max(0.0, min(100.0, self.hype + delta))
        self._because(delta, text)

    def _pick(self, lines: list[str]) -> str:
        said = {x: i for i, x in enumerate(self._lines)}
        fresh = [x for x in lines if x not in said]
        return self.dice.choice(fresh) if fresh else min(lines, key=lambda x: said[x])

    def say(self, moment: str, who: str | None = None, text: str | None = None, gap: float = 3.2) -> bool:
        if self.t - self._talk < gap:
            return False
        fits = [p for p in PEOPLE if (who is None or p["id"] == who) and self.t - self._spoke.get(p["id"], -99) > 14]
        if not fits:
            return False
        ours = [x for x in (self.plan.get("lines") or {}).get(moment, []) if x["text"] not in self._lines and any(p["id"] == x["who"] for p in fits)]
        if who is None and text is None and ours and self.dice.random() < .75:  # about this very song
            x = self.dice.choice(ours)
            fits, text = [p for p in fits if p["id"] == x["who"]], x["text"]
        elif who is None:  # the people who feel it most speak up
            sign = 1 if moment in ("drop", "love", "build") else -1
            fits.sort(key=lambda p: -sign * self.feel[p["id"]] + self.dice.random() * 30)
        p = fits[0]
        if text is None:
            text = self._pick(p["says"][moment])
        self._lines.append(text)
        self._spoke[p["id"]] = self._talk = self.t
        self._emit("say", who=p["id"], name=p["name"], text=text, moment=moment)
        return True

    def new_song(self, song: dict) -> None:
        old, self.song = self.song, dict(song)
        if old and old.get("title") == song.get("title") and old.get("artist") == song.get("artist"):
            return
        self.song_since = self.last_change = self.t
        self.heard, self.plan = {}, {}
        self.bored = max(0.0, self.bored - .5)
        if song.get("title"):
            self.started = self.t if self.started is None else self.started
            if self.played and self._felt[1] > 20:
                self.played[-1]["felt"] = round(self._felt[0] / self._felt[1], 2)
            self._felt = [0.0, 0.0]
            self._remember()
            kind = self.memory.of(song, self.night) if self.memory else ""
            self.song["known"] = kind
            again = any(p["title"] == song["title"] and p["artist"] == song.get("artist", "") for p in self.played)
            self.played.append({"title": song["title"], "artist": song.get("artist", ""), "bpm": song.get("bpm", 0), "key": song.get("key", ""), "genre": song.get("genre", ""), "id": song.get("id", ""), "at": round(self.t, 1), "hype": round(self.hype)})
            if again and self.strict:
                self._boo("again", 5 * self._j, "they already heard this one tonight")
            if kind == "favourite" and not again:
                self.trust = min(1.0, self.trust + .06)
                self._push(8, "they know this one from another night")
                self._emit("anthem", title=song["title"])
                self._cheered = self.t
                self._emit("cheer", part=round(min(1.0, .5 + self.hype / 150), 2))
                self._shout(CHEER["anthem"], sorted(PEOPLE, key=lambda p: -self.liking(p, song.get("genre", ""), song.get("bpm", 0)) + self.dice.random() * .4), "cheer", 3)
            elif kind == "sore" and self.strict >= .5:
                self._boo("sore", 3 * self._j, "it cleared the floor last time")
        self._old, self._judge_at = (old or {}), self.t + 14  # they listen for a moment before they make up their minds
        g = song.get("genre", "")
        self._emit("song", title=song.get("title", ""), artist=song.get("artist", ""), genre=g)

    def _remember(self) -> None:
        if not self.memory or not self.played:
            return
        s = self.played[-1]
        if self.t - s["at"] - s.get("rest", 0) < 45:
            return
        part = [h for t, h in self.curve if t >= s["at"] + 10]
        if part:
            top = sorted(part)[len(part) // 3:]  # its better two thirds: intros and outros do not count
            self.memory.played(s, sum(top) / len(top), self.night)

    def spots(self, name: str) -> None:
        if name:
            who = self.dice.choice([p["id"] for p in PEOPLE if p["id"] in ("bedroom", "critic", "rail", "raver", "purist", "shuffler")])
            self._talk = -99.0
            self.say("love", who=who, text=self._pick(SPOT).format(name), gap=0)
            self._push(2, f"somebody recognised {name} coming in")

    def ai_heard(self, heard: dict) -> None:
        """What the AI made of the last few seconds: a genre, a mood and what people would say about it."""
        self.heard = heard
        if heard.get("genre") and not self.song.get("genre"):
            self.song["genre"] = heard["genre"]
        for line in heard.get("lines", [])[:3]:
            self._later = getattr(self, "_later", deque(maxlen=4))
            self._later.append(line)

    def foresee(self, plan: dict) -> None:
        if self.plan:
            return
        self.plan = plan
        if plan.get("genre") and not self.song.get("genre"):
            self.song["genre"] = plan["genre"]
        self.song["move"] = plan.get("move", "")
        self.song["light"] = plan.get("lasers") or {}

    def _live_it(self, ear: dict) -> None:
        """What they do with a song they have a feeling for: hold up a sign, sing along, open the floor by themselves."""
        title, build = self.song.get("title", ""), ear["section"] == "build" and (ear.get("build") or 0)
        if not self.plan or not title:
            return
        if self.plan.get("sign") and self._signed != title and self.hype > 50 and self.t - self.song_since > 25 and (build or ear["section"] == "drop"):
            self._signed = title
            self._emit("sign", text=self.plan["sign"])
        if self.plan.get("pit") and self._opened != title and self.t - self._pit_at > 900 and self.pit is None and self.hype > 70 and build and .35 < build < .75:
            self._opened, self._pit_at = title, self.t
            self._ask_pit(ear)

    def liking(self, p: dict, genre: str, bpm: float) -> float:
        if genre:
            v = max((closeness(genre, g) for g in p["likes"]), default=.3)
            if genre in p["dislikes"]:
                v = 0.0
        else:
            v = .5
        lo, hi = p["bpm"]
        if bpm:
            b = next((bpm * k for k in (1, 2, .5) if lo <= bpm * k <= hi), 0)
            v = v * .75 + (.25 if b else 0.0)
        return v

    def step(self, dt: float, ear: dict, moments: list[dict], decks: dict) -> None:
        self.t += dt
        playing = ear["section"] != "silence"
        genre, bpm = self.song.get("genre", ""), self.song.get("bpm") or ear["bpm"]
        for m in moments:
            self._moment(m)
        self._hushed = 0.0 if playing else self._hushed + dt
        if self.pit is not None and (self.t - self.pit > 150 or self._hushed > 4):  # nothing came, so it fills up again
            self._shut_pit("faded")
        if self.resting and self.started is not None:
            self.rest += dt
            if self.played:
                self.played[-1]["rest"] = round(self.played[-1].get("rest", 0) + dt, 2)
        # two songs at once: do they fit?
        blend = decks.get("blend")
        if blend and playing:
            k, _ = key_match(blend["keys"][0], blend["keys"][1])
            off = abs(blend["off"])
            bear = 4 - 3 * self.strict  # how far apart two tempos may be before they mind; keys never matter
            bad = (off > bear) * min(1.0, off / 5) if self.strict else 0.0
            ms, slip = abs(blend["ms"]) if blend.get("ms") is not None else None, 0.0
            if ms is not None and blend["even"] > .3:
                if self.strict:  # beats that do not fall together, even at the same tempo
                    slip = max(0.0, min(1.0, (ms - (95 - 40 * self.strict)) / 60))
                self._fits[0] += dt
                self._fits[1] += ms * dt
                if blend.get("bars") is not None:
                    self._fits[2] += dt
                    self._fits[3] += dt * (abs(blend["bars"]) < .6)
            beat_off = slip > bad
            bad = max(bad, slip)
            self.mix += ((1 - min(1.0, bad)) - self.mix) * min(1, dt * .6)
            if off < .8 and blend["even"] > .3 and not (ms or 0) > 95:
                self.blended += dt
                self._melt = max(self._melt, k)
                if self.blended > 9 and not self._praised:
                    self._praise()
            if bad > .3:
                self.blended = 0.0
                self._clash_since = self.t if self._clash_since is None else self._clash_since
                if self.t - self._clash_since > 2.5:
                    self.hype = max(0, self.hype - dt * 2.4 * bad * self._j)
                    if self.t - self._clash_said > 16:
                        self._clash_said = self.t
                        self._emit("clash", off=round(off, 1))
                        self.trust = max(0.0, self.trust - .15 * bad)
                        why = f"beats {ms} ms apart" if beat_off else f"tempos {off:.1f}% apart"
                        if self.strict >= .3:
                            self._boo("beat" if beat_off else "mix", 7 * bad * self._j, why)
                        else:
                            self._because(-3 * bad * self._j, why)
                            self.say("clash", gap=1.5)
            else:
                self._clash_since = None
        else:
            if self.blended > 4 and not self._praised:
                self._praise()
            if not blend:
                self.blended, self._praised, self._melt, self._fits = 0.0, False, 0.0, [0.0, 0.0, 0.0, 0.0]
            self._clash_since = None
            self.mix += (1 - self.mix) * min(1, dt * .1)
        # tension: it winds up with a build, and somebody has to let it go
        if playing:
            self._felt[0] += ear["energy"] * dt
            self._felt[1] += dt
        if ear["section"] == "build":
            self.tense, self._calmed = max(self.tense, ear.get("build") or 0.0), 0.0
        elif self.tense:
            self._calmed += dt
            if self._calmed > 3:
                if self.tense > .75 and ear["section"] != "drop" and self.strict:
                    self.trust = max(0.0, self.trust - .06)
                    if self.strict >= .3:
                        self._boo("tease", 5 * self._j, "they were waiting for that drop")
                    else:
                        self._push(-2 * self._j, "they were waiting for that drop")
                self.tense = 0.0
        # legs: a long peak uses them up, and a gentle stretch brings them back
        if playing:
            tired = self.legs < .35
            self.legs = max(0.0, min(1.0, self.legs - (dt / 2700 * max(0.0, self.hype - 62) / 28 if ear["energy"] > .45 else -dt / 260)))
            if self.strict and tired and self.t - self._ached > 240:
                self._ached = self.t
                self._shout(LEGS, sorted(PEOPLE, key=lambda p: p["patience"] + self.dice.random() * .5), "bored", 2)
                self._because(-1.0, "tired legs, a gentle one would be kind")
            if self.strict and self.legs < .5 and ear["energy"] < .4 and self.t - self.song_since > 20 and self.t - self._breathed > 600:
                self._breathed = self.t
                self.trust = min(1.0, self.trust + .08)
                self._push(4, "you let them catch their breath")
                self._shout(REST, sorted(PEOPLE, key=lambda p: -p["patience"] + self.dice.random() * .5), "love", 2)
        # a favourite's chorus is sung along to
        part, self._part = self._part, ear.get("part") or ""
        if (self.song.get("known") == "favourite" or self.plan.get("sing") and self.hype > 58) and self._part == "Chorus" and part != "Chorus" and self.t - self._sung > 40:
            self._sung = self.t
            self._emit("scene", what="sing", secs=16)
        if playing:
            self._live_it(ear)
        # what everyone would settle at
        like = sum(self.liking(p, genre, bpm) for p in PEOPLE) / len(PEOPLE)
        room = self.taste().get(genre, .35) if genre else .5
        since = self.t - self.last_change
        w = min(1.0, self.strict * 1.5)  # how much they judge, against simply moving with the music
        long = (70 + 60 * self.place["calm"]) * (1.5 - self.strict * .8)
        self.bored = min(1.0, self.bored + dt / 90 * self._j) if playing and since > long and self.strict else max(0.0, self.bored - dt / 40)
        section = {"drop": 16, "groove": 4, "build": 9, "breakdown": 0, "silence": -30}[ear["section"]]
        self.opened = self.opened or playing
        section += 20 * self.tense * (ear["section"] == "build")  # the closer the drop, the more they boil
        with_it = 20 + 52 * ear["energy"] + 1.5 * section  # the song's own energy
        judged = 14 + 34 * room + 16 * like + 26 * ear["energy"] + section - 34 * self.bored
        judged -= 14 * max(0.0, .4 - self.legs) / .4
        want = with_it * (1 - w) + judged * w if playing else (5 + 22 * (1 - w)) if self.opened else 38  # before the first song they just wait
        speed = ((.05 if want > self.hype else .028) * w + .16 * (1 - w)) if playing else .09  # without judgement they follow the song closely
        if ear["section"] == "build" and want > self.hype:
            speed = max(speed, .1 + .2 * self.tense)
        self.hype += (want - self.hype) * min(1, speed * dt)
        self.hype = max(0.0, min(100.0, self.hype))
        goal = .12 + .88 * (self.hype / 100) ** .8 if w else max(.62, .4 + .6 * self.hype / 100)
        self.fill += (goal - self.fill) * min(1, dt * (.035 if goal > self.fill else .022))
        for i, p in enumerate(PEOPLE):
            mine = 100 * self.liking(p, genre, bpm) * (1 - .6 * self.bored * (1.3 - p["patience"])) * (.45 + .55 * ear["energy"]) + 18 * (ear["section"] == "drop")
            along = self.hype + 18 * (p["energy"] - .55)
            v = mine * w + along * (1 - w) if playing else 12 + 30 * (1 - w) if self.opened else 50
            self.feel[p["id"]] += (max(0, min(100, v)) - self.feel[p["id"]]) * min(1, dt * (.08 + .3 * (1 - w)))
        if self._judge_at is not None and playing and self.t >= self._judge_at:
            self._judge_at = None
            self._verdict(genre, bpm)
        self._chat(ear, playing)
        self.best = max(self.best, self.hype)
        if self.started is not None and not self.resting and (not self.curve or self.t - self.curve[-1][0] >= 2):
            self.curve.append([round(self.t, 1), round(self.hype, 1)])

    @property
    def _j(self) -> float:
        return self.strict * 2

    def _shout(self, lines: list[str], people: list[dict], moment: str, many: int) -> None:
        for p in people[:many]:
            self._talk = self._spoke[p["id"]] = -99
            self.say(moment, who=p["id"], text=self._pick(lines), gap=0)

    def _cheer(self, by: float, why: str, kind: str = "any") -> None:
        if self.t - self._cheered < 12:
            self._push(by * .5, why)
            return
        self._cheered = self.t
        self._push(by, why)
        self._emit("cheer", part=round(min(1.0, .35 + self.hype / 150), 2))
        self._shout(CHEER[kind], sorted(PEOPLE, key=lambda p: -self.feel[p["id"]] + self.dice.random() * 30), "cheer", 2)

    def _boo(self, kind: str, by: float, why: str) -> None:
        if not self.strict:
            return
        self._push(-by, why)
        if self.strict < .2:  # an easygoing crowd only grumbles
            return
        if self.t - self._booed < 28 - 14 * self.strict:
            return
        self._booed = self.t
        self._emit("boo", part=round(min(.9, .15 + .65 * self.strict), 2), why=kind)
        self._shout(BOO[kind], sorted(PEOPLE, key=lambda p: self.feel[p["id"]] + self.dice.random() * 30), "boo", 1 + (self.strict > .5) + (self.strict > .8))

    def _verdict(self, genre: str, bpm: float) -> None:
        """What they think of the song you chose: does it suit the place and the people, and does it follow from the last one."""
        if not self.strict:
            return
        good, bad = [], []
        fit = self.taste().get(genre) if genre else None
        if fit is not None:
            (good if fit > .55 else bad if fit < .25 + .15 * self.strict else []).append((abs(fit - .4) * 1.4, f"{genre} {'suits' if fit > .55 else 'is a hard sell at'} the {self.place['name'].lower()}"))
        o = self._old
        if o.get("bpm") and bpm:
            t, off = tempo_match(o["bpm"], bpm)
            near = closeness(genre, o["genre"]) if o.get("genre") and genre else None
            if t < .25 and abs(off) > 9:
                bad.append((.3, f"a jump from {round(o['bpm'])} to {round(bpm)} BPM"))
            elif abs(off) < 6 and near is not None and .5 <= near < 1:
                good.append((.36, f"a nice turn from {o['genre']} to {genre}"))
            elif abs(off) < 4 and near == 1:
                good.append((.3, "it follows the last song nicely"))
        # a set needs a shape: a breather after a peak is good taste, one after another loses them
        now, before = self._felt[0] / self._felt[1] if self._felt[1] > 8 else None, [x["felt"] for x in self.played[-4:-1] if "felt" in x]
        if now is not None and before:
            if self.legs < .45 and now < .5:
                good.append((.3, "exactly the rest they needed"))
            elif now < .4 and len(before) > 1 and max(before[-2:]) < .45 and self.place["calm"] < .7:
                bad.append((.35, "three gentle ones in a row"))
            elif now < .5 and before[-1] > .62:
                good.append((.12, "a breather at the right time"))
            elif now > .62 and before[-1] < .5:
                good.append((.22, "it picks the room back up"))
        same = [x["genre"] for x in self.played[-7:]]
        if self.strict > .5 and len(same) == 7 and genre and len(set(same)) == 1:
            bad.append((.16, f"seven {genre} songs in a row"))
        v = sum(x for x, _ in good) - sum(x for x, _ in bad) * (.5 + self.strict) * (1 - .5 * self.trust)
        if v > .1 + .15 * self.strict:
            self.trust = min(1.0, self.trust + .05)
            self._cheer(4 + 8 * min(1, v), good[-1][1], "pick")
        elif v < -(.5 - .4 * self.strict):
            self.trust = max(0.0, self.trust - .08)
            self._boo("pick", (4 + 8 * min(1, -v)) * self._j, max(bad)[1])
        elif bad:
            self._push(-2 * self._j, max(bad)[1])
        elif good:
            self._push(2, max(good)[1])

    def _praise(self) -> None:
        self._praised = True
        self.last_change = self.t
        long, (n, gap, m, lined) = self.blended > 8, self._fits
        tight, phrased = n > 3 and gap / n < 32, m > 3 and lined / m > .7
        self.trust = min(1.0, self.trust + .08 + .05 * tight + .07 * phrased)
        if long and tight and phrased:
            self._push(11, "beats locked and right on the phrase")
            self._emit("praise", who=max(self.feel, key=self.feel.get), perfect=True)
            self._cheered = self.t
            self._emit("cheer", part=round(min(1.0, .5 + self.hype / 140), 2))
            self._shout(CHEER["perfect"], sorted(PEOPLE, key=lambda p: -self.feel[p["id"]] + self.dice.random() * 30), "cheer", 3)
            return
        self._push((7 if long else 4.5) + 1.5 * phrased, "it came in right on the phrase" if phrased else "those two songs melted together" if self._melt > .7 else "long smooth blend" if long else "clean mix")
        who = [p for p in PEOPLE if self.t - self._spoke.get(p["id"], -99) > 14] or PEOPLE
        p = self.dice.choice(sorted(who, key=lambda p: -self.feel[p["id"]])[:7])
        self.say("mix", who=p["id"], text=self._pick(MIX[p["id"]]), gap=.8)
        self._emit("praise", who=p["id"])
        if long:
            self._cheered = self.t
            self._emit("cheer", part=round(min(1.0, .3 + self.hype / 140), 2))

    def _moment(self, m: dict) -> None:
        kind, power = m["kind"], m.get("power", .5)
        if kind == "drop":
            fresh = min(1.0, (self.t - getattr(self, "_drop_at", -60)) / 30)  # one drop after another wears off
            self._drop_at = self.last_change = self.t
            gain = (6 + 16 * power) * (.4 + .6 * fresh) * (.6 + .4 * self.mix) * (.85 + .35 * self.tense)
            self.tense = 0.0
            if self.pit is not None:
                self._shut_pit("drop")
                self._push(7, "the pit closed on the drop")
                self._shout(CHEER["moshed"], sorted(PEOPLE, key=lambda p: -p["energy"] + self.dice.random() * .5), "cheer", 2)
            show = "double" if m.get("double") else "swap" if m.get("swap") else "made" if m.get("made") else ""
            self._push(gain + (9 if show == "double" else 5 if show else 0), "DOUBLE DROP" if show == "double" else "you swapped on the drop" if show == "swap" else "you built that drop by hand" if show else "that drop landed" if power < .75 else "huge drop")
            self._emit("drop", power=round(power, 2), **({"how": show} if show else {}))
            if show:
                self.trust = min(1.0, self.trust + .12)
                self._cheered = self.t
                self._emit("cheer", part=1.0 if show == "double" else round(min(1.0, .5 + self.hype / 140), 2))
                self._shout(CHEER[{"double": "double", "made": "made"}.get(show, "perfect")], sorted(PEOPLE, key=lambda p: -self.feel[p["id"]] + self.dice.random() * 30), "cheer", 3)
                return
            if power > .5 and self.hype > 45 and self.t - self._cheered > 20:
                self._cheered = self.t
                self._emit("cheer", part=round(min(1.0, .3 + self.hype / 130), 2))
            self.say("drop", gap=.4)
        elif kind == "bass swap":
            self.last_change = self.t
            self.trust = min(1.0, self.trust + .08)
            self._push(5, "a clean bass swap")
            self._emit("praise", who=max(self.feel, key=self.feel.get))
            self._shout(CHEER["swap"], sorted(PEOPLE, key=lambda p: -p["patience"] + self.dice.random() * .8), "mix", 1)
        elif kind == "mud":
            if self.strict >= .5:
                self._boo("mud", 4 * self._j, "two basslines at once")
            elif self.strict:
                self._because(-1.0, "two basslines at once")
        elif kind == "build":
            self.last_change = self.t
            self._emit("build")
            self.say("build", gap=2)
        elif kind == "breakdown":
            self.last_change = self.t
            self._emit("breakdown")
        elif kind == "silence":
            self._emit("silence")
            if self.started is not None:
                if self.strict >= .3:
                    self._boo("stop", 9 * self._j, "the music stopped")
                else:
                    self.say("silence", gap=.5)
        elif kind == "music":
            self._emit("music")

    def _chat(self, ear: dict, playing: bool) -> None:
        if not playing:
            if self.started is not None and self.dice.random() < .004:
                self.say("silence", gap=6)
            return
        later = getattr(self, "_later", None)
        if later and self.t - self._talk > 5:
            x = later.popleft()
            self.say("love", who=x.get("who"), text=x["text"])
        elif self.bored > .35 and self.t - self._talk > 9 - 4 * self.bored:
            self.say("bored")
        elif ear["energy"] < .22 and ear["section"] == "groove" and self.t - self._talk > 14:
            self.say("empty")
        elif self.hype > 68 and self.t - self._talk > 10:
            self.say("love")

    CALLS = {"hands": "Hands up", "low": "Get low", "noise": "Make some noise", "clap": "Clap", "pit": "Open the pit"}

    def call(self, what: str, ear: dict) -> dict:
        """You ask the crowd for something. It works when they like you already and the moment is right."""
        if what not in self.CALLS:
            raise ValueError("Unknown call.")
        if what == "pit":
            return self._ask_pit(ear)
        ago = self.t - getattr(self, "_called", -99)
        self._called = self.t
        right = {"hands": ear["section"] in ("breakdown", "build", "drop"), "low": ear["section"] == "build" or ear["build"] > .3, "noise": self.t - getattr(self, "_drop_at", -99) < 12 or ear["section"] == "silence", "clap": ear["section"] in ("groove", "breakdown")}[what]
        if ear["section"] == "silence" and what != "noise":
            right = False
        chance = self.hype / 100 * .55 + (.45 if right else .05) - (.5 if ago < 20 else 0)
        part = max(0.0, min(1.0, chance))
        if part > .5:
            self._push(5 * part, f"they answered \"{self.CALLS[what].lower()}\"")
            self.last_change = self.t
        elif ago < 20:
            self._push(-2.5 * self._j, "you asked them again too soon")
        else:
            self._push(-1.5 * self._j, f"wrong moment for \"{self.CALLS[what].lower()}\"")
        self._emit("call", what=what, part=round(part, 2))
        return {"part": round(part, 2), "right": right}

    def _ask_pit(self, ear: dict) -> dict:
        """They step back and leave a hole in the middle until the drop. Ask again and it closes at once."""
        if self.pit is not None:
            self._shut_pit("closed")
            return {"part": 1.0, "right": True}
        if ear["section"] == "silence":
            self._emit("call", what="pit", part=0.0)
            return {"part": 0.0, "right": False}
        self.pit = self.t
        part = round(max(.65, min(1.0, .5 + self.hype / 180)), 2)
        wall = self.song.get("genre") in ("dubstep", "drum and bass", "hard techno", "hardstyle", "trap", "rock") and self.hype > 55
        self._emit("pit", what="open", part=part, x=.5 if wall else round(self.dice.uniform(.36, .64), 2), wall=wall)
        self.last_change = self.t
        self._shout(CHEER["wall" if wall else "pit"], sorted(PEOPLE, key=lambda p: -p["energy"] + self.dice.random() * .5), "cheer", 2)
        self._emit("call", what="pit", part=part)
        return {"part": part, "right": True}

    def _shut_pit(self, how: str) -> None:
        self.pit = None
        self._emit("pit", what=how)

    def effect(self, what: str, ear: dict) -> None:
        ago = self.t - getattr(self, "_effect", -99)
        self._effect = self.t
        self._emit("effect", what=what)
        if ago > 25 and self.t - getattr(self, "_drop_at", -99) < 8:
            self._push(3, "the show hit with the drop")

    def keep(self) -> dict:
        return {"venue": self.venue, "t": self.t, "hype": self.hype, "fill": self.fill, "started": self.started, "played": self.played, "curve": self.curve, "best": self.best, "song": self.song, "trust": self.trust, "rest": self.rest, "legs": self.legs}

    def back(self, d: dict) -> None:
        self.t, self.hype, self.fill, self.started, self.played, self.curve, self.best = d["t"], d["hype"], d["fill"], d["started"], list(d["played"]), [list(x) for x in d["curve"]], d["best"]
        self.song, self.opened, self.trust = dict(d["song"]), True, float(d.get("trust", .3))
        self.rest, self._hushed = float(d.get("rest", 0)), 31.0  # it comes back quietly, until something plays
        self.legs = float(d.get("legs", 1.0))
        self.song_since = self.last_change = self.t

    def recap(self) -> dict:
        c = [h for _, h in self.curve]
        songs = []
        for i, s in enumerate(self.played):
            end = self.played[i + 1]["at"] if i + 1 < len(self.played) else self.t
            part = [h for t, h in self.curve if s["at"] <= t <= end]
            songs.append({**s, "secs": round(max(0, end - s["at"] - s.get("rest", 0))), "avg": round(sum(part) / len(part)) if part else None, "moved": round(part[-1] - part[0]) if len(part) > 1 else 0})
        long = [s for s in songs if s["avg"] is not None and s["secs"] >= 40]
        best = max(long, key=lambda s: s["avg"], default=None)
        low = min(long, key=lambda s: s["moved"], default=None)
        return {"minutes": round(self.mins), "songs": songs, "average": round(sum(c) / len(c)) if c else 0, "peak": round(max(c, default=0)), "best": best,
                "lost": low if low and low is not best and low["moved"] <= -8 else None, "curve": self.curve[:: max(1, len(self.curve) // 300)], "venue": self.place["name"]}

    def snapshot(self) -> dict:
        return {"hype": round(self.hype, 1), "fill": round(self.fill, 3), "holds": self.place["holds"], "bored": round(self.bored, 2), "trust": round(self.trust, 2), "tense": round(self.tense, 2), "pit": self.pit is not None, "legs": round(self.legs, 2), "mix": round(self.mix, 2), "venue": self.venue, "place": self.place["name"],
                "feel": {k: round(v) for k, v in self.feel.items()}, "why": list(self.why)[-4:], "strict": self.strict, "t": round(self.t, 1)}
