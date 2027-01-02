"""Runs the party: watches rekordbox and the controller, listens, and moves the crowd along."""

from __future__ import annotations

import threading
import time
from collections import deque

import numpy as np

from .browse import Browser, may_look
from .ear import Ear
from .flx4 import Controller, Hands
from .foresight import Foresight
from .hands import NEUTRAL, Basses, Tease, eq_of, newest, turned
from .library import Library
from .memory import Memory, called
from .night import Night
from .room import VENUES, Room
from .score import Score
from .screen import Rekordbox, ScreenProblem
from .sound import Sound


def on_air(decks: list[dict], cross: float | None, playing: set[int]) -> dict[int, float]:
    out = {}
    c = .5 if cross is None else cross
    for d in decks:
        if d["no"] not in playing:
            out[d["no"]] = 0.0
            continue
        side = min(1.0, 2 * (1 - c)) if d["no"] % 2 else min(1.0, 2 * c)
        out[d["no"]] = round((1.0 if d.get("fader") is None else d["fader"]) * side, 3)
    return out


def blend(decks: list[dict], air: dict[int, float]) -> dict | None:
    two = sorted((d for d in decks if air.get(d["no"], 0) > .22), key=lambda d: -air[d["no"]])[:2]
    if len(two) < 2 or not two[0]["bpm"] or not two[1]["bpm"]:
        return None
    a, b = two
    off = min(((a["bpm"] / (b["bpm"] * k) - 1) * 100 for k in (1, 2, .5)), key=abs)
    return {"off": round(off, 2), "keys": [a["key"], b["key"]], "even": round(air[b["no"]] / air[a["no"]], 2), "decks": [a["no"], b["no"]]}


class Show:
    def __init__(self, library: Library, rb: Rekordbox | None = None, brain=None, sky=None, log=lambda m: None):
        self.library, self.rb, self.brain, self.sky, self.log = library, rb or Rekordbox(), brain, sky, log
        self.ear, self.room, self.hands, self.night = Ear(), Room(), Hands(), Night()
        self.hands.felt = lambda: self.nudge.set()
        self.list = Browser(self.rb, library)
        self.sound, self.flx4 = Sound(self.ear), Controller(self.hands)
        self.lock = threading.RLock()
        self.nudge = threading.Event()  # something changed: step now, not at the next turn
        self.steps, self._stepped = 0, threading.Condition()
        self.decks: list[dict] = []
        self.cross: float | None = None
        self.air: dict[int, float] = {}
        self.eq: dict[int, dict] = {}  # how much bass, middle and treble of each deck gets through
        self.tease, self.basses = Tease(), Basses()
        self.memory, self._hinted = Memory(), ""
        self.room.memory = self.memory
        self.foresight = Foresight(None, brain.say) if brain else None
        self._shown_cross: float | None = None
        self.fx: list[dict] = []
        self._times: dict[str, deque] = {}
        self.list_seen = -99.0  # when the list was last on screen here
        self.playing: set[int] = set()
        self.read_at = 0.0  # when the decks were last read
        self.screen_problem = "Not looked yet."
        self.ai_on, self.ai_at, self.ai_problem = True, 0.0, ""
        self.scores: dict[str, Score | None] = {}
        self.clock: dict[int, dict] = {}  # where each deck is, kept smooth between readings
        self.exact = False  # whether the crowd follows the song's own beat grid now
        self._section = ""
        self._gap, self._phrase, self._pair = 0j, 0j, ()  # how the beats and the phrases of two songs lie on each other
        self._hits: dict[int, float] = {}
        self._took: tuple[int, float] = (0, -999.0)
        self._gone: dict[int, tuple[float, float, float, float]] = {}
        self._songs: dict[tuple, dict | None] = {}
        self._songs_from = -1
        self._main, self._main_since, self._heard_for = 0, 0.0, 0.0
        self._run = threading.Event()
        self._busy = threading.Lock()  # held while a song is being loaded, so nothing else touches rekordbox
        self._moves = 0.0
        self.want_sound, self._tried = "", 0.0  # what to listen to whenever it is there

    def song_of(self, d: dict) -> dict:
        k = (d["title"], d["artist"])
        if self._songs_from != self.library.stamp:
            self._songs.clear()
            self._songs_from = self.library.stamp
        if k not in self._songs:
            if len(self._songs) > 400:
                self._songs.clear()
            self._songs[k] = self.library.match(d["title"], d["artist"], d.get("own") or d["bpm"])
        s = self._songs[k]
        return {"title": d["title"], "artist": d["artist"], "bpm": d["bpm"] or (s or {}).get("bpm", 0), "key": d["key"] or (s or {}).get("key", ""), "genre": (s or {}).get("genre", ""), "id": (s or {}).get("id", ""), "cues": (s or {}).get("cues", []), "secs": (s or {}).get("secs", 0), "own": d.get("own") or (s or {}).get("bpm", 0)}

    def _tick(self, reads: list[tuple[int, float | None]], now: float) -> None:
        """Keep each deck's place exact. rekordbox shows tenths of a second, so the true place lies between that number and the next.
        Asked often enough, the moment a tenth changes pins it down to a few thousandths."""
        for no, g in reads:
            c = self.clock.get(no)
            if g is None or c is None:
                continue
            was = self._gone.get(no)
            if was is None:
                self._gone[no] = (g, now, 0.0, now)
            elif abs(g - was[0]) > .05:
                if 0 < g - was[0] < (now - was[1]) * 2 + .6:
                    self.playing.add(no)
                self._gone[no] = (g, now, 0.0, now)
            else:  # only time spent looking counts: when the Mac was busy for a moment, the deck did not stop
                seen = was[2] + min(.05, now - was[3])
                self._gone[no] = (g, was[1], seen, now)
                if seen > self._still(no, now, c["speed"]):
                    self.playing.discard(no)
            on = no in self.playing
            here = c["at"] + (now - c["t"]) * c["speed"] * c["on"]
            if not on or here < g - .3 or here > g + .4:  # standing still, or moved by hand
                here = g + .05 if on or abs(here - g - .05) > .06 else here
            else:
                here = min(max(here, g), g + .1)
            c.update(at=here, t=now, on=on)

    def _still(self, no: int, now: float, speed: float) -> float:
        """How long the clock has to stand before a deck counts as stopped. When you just pressed play or cue on the controller, that is nearly at once."""
        pressed = any(m["deck"] == no and m["what"] in ("play", "cue") and now - m["t"] < .8 for m in self.hands.moves[-6:])
        return max(.14, .115 / max(.3, speed)) if pressed else max(.2, .18 / max(.3, speed))

    def _mix(self, now: float) -> None:
        """Faders, crossfader and EQ as they are this moment: from the controller while you move it, otherwise from rekordbox."""
        m = self.hands.moved if self.flx4.connected else {}
        self.cross = newest(self._shown_cross, m.get((0, "cross")), now)
        for d in self.decks:
            no, knobs = d["no"], d.get("eq") or []
            if "shown" in d:
                d["fader"] = newest(d["shown"], m.get((no, "fader")), now)
            stems = any(n.startswith(("VOCA", "DRUM")) for n, _ in knobs)
            fast = {b: turned(m[no, b][0]) for b in ("low", "mid", "high") if (no, b) in m and now - m[no, b][1] < 1.0} if not stems else {}
            self.eq[no] = eq_of(knobs, fast) if knobs or fast else dict(NEUTRAL)
        self.air = on_air(self.decks, self.cross, self.playing)

    def _loop(self, d: dict) -> float | None:
        lit = self.list.lights["decks"].get(d["no"], {}) if time.monotonic() - self.list.lit_at < 1.5 else {}
        text = str((d.get("gear") or {}).get("loop") or "")
        if not lit.get("looping") or not text:
            return None
        a, _, b = text.partition("/")
        try:
            return float(a) / float(b or 1)
        except (ValueError, ZeroDivisionError):
            return None

    def tick(self, reads: list[tuple[int, float | None]], now: float) -> None:
        with self.lock:
            was = set(self.playing)
            self._tick(reads, now)
        if was != self.playing:
            self.nudge.set()

    _felt_at = -99.0  # when something was last moved in rekordbox
    _turned_at = -99.0  # the same for a knob
    _level: dict | None = None

    def levels(self, got: dict, now: float) -> None:
        """A fader, the crossfader or a knob moved in rekordbox's window: pass it on at once."""
        was = self._level
        got = {**got, "eq": got["eq"] or (was["eq"] if was else {})}  # a quick look leaves the knobs out
        if got == was:
            return
        self._level, first = got, was is None
        if was and got["eq"] != was["eq"]:
            self._turned_at = now
        with self.lock:
            self._shown_cross = got["cross"]
            for d in self.decks:
                if d["no"] in got["faders"]:
                    d["shown"] = got["faders"][d["no"]]
                if got["eq"].get(d["no"]):
                    d["eq"] = got["eq"][d["no"]]
            self._mix(now)
        if not first:
            self._felt_at = now
            self.nudge.set()

    def saw(self, got: dict, now: float) -> None:
        look = [(d["title"], d["bpm"], d.get("fader"), d.get("eq"), d.get("gear")) for d in got["decks"]], got["cross"]
        was, moved = set(self.playing), look != self._look
        self._look = look
        try:
            self._saw(got, now)
        finally:
            if moved or was != self.playing:  # only once it is all in place
                self.nudge.set()

    def _saw(self, got: dict, now: float) -> None:
        with self.lock:
            self.decks, self.cross, self.read_at, self.fx = got["decks"], got["cross"], now, got.get("fx", [])
            for d in self.decks:
                if not d["loaded"] or d["gone"] is None:
                    self.playing.discard(d["no"]), self._gone.pop(d["no"], None), self.clock.pop(d["no"], None)
                    continue
                c = self.clock.setdefault(d["no"], {"title": None, "at": d["gone"] + .05, "t": now, "speed": 1.0, "on": False})
                if c["title"] != d["title"]:
                    c.update(title=d["title"], at=d["gone"] + .05, t=now, on=False)
                    c.pop("was", None)
                    self._gone.pop(d["no"], None)
                speed = d["bpm"] / d["own"] if d.get("own") and d["bpm"] and .5 < d["bpm"] / d["own"] < 2 else 1.0
                if speed != c["speed"]:  # carry on from here at the new speed
                    c["at"], c["t"] = c["at"] + (now - c["t"]) * c["speed"] * c["on"], now
                    c["speed"] = speed
            self._tick([(d["no"], d["gone"]) for d in self.decks if d["loaded"]], now)
            self._shown_cross = got["cross"]
            for d in self.decks:
                d["shown"] = d.get("fader")
            self._mix(now)
            best = max(self.decks, key=lambda d: self.air.get(d["no"], 0), default=None)
            if best is None or self.air.get(best["no"], 0) < .12:
                return
            main = next((d for d in self.decks if d["no"] == self._main), None)
            mine = self.air.get(self._main, 0)
            song = self.song_of(best)
            changed = main is None or best["no"] != self._main and self.air[best["no"]] > mine + .15 or best["no"] == self._main and (song["title"], song["artist"]) != (self.room.song.get("title"), self.room.song.get("artist"))
            if changed:
                if not self._main_since:
                    self._main_since = now
                if now - self._main_since >= 1.5:  # a quick cut back is not a new song
                    if main is not None and best["no"] != self._main:
                        self._took = (best["no"], now)
                    self._main, self._main_since = best["no"], 0.0
                    self.ear.new_song()
                    self.room.new_song(song)
                    self.ai_at = min(self.ai_at, time.monotonic() - 15)
            else:
                self._main_since = 0.0
            m = next((d for d in self.decks if d["no"] == self._main), None)
            self.ear.hint = m["bpm"] if m and m["bpm"] else 0.0

    def _watch(self) -> None:
        look, bad = 0.0, None
        while self._run.is_set():
            t = time.monotonic()
            if t - look > 3:
                look = t
                self.flx4.look()
            if not self._busy.locked():
                try:
                    if not self.rb.allowed():
                        raise ScreenProblem("needs permission")
                    got = self.rb.read()
                    self.screen_problem = "" if got["decks"] else "rekordbox's decks are not on screen. Use Performance mode."
                    self.saw(got, time.monotonic())
                    bad = None
                    self._took_ms("read", t)
                except ScreenProblem as exc:
                    bad = bad or t
                    if self.decks and t - bad < 1.5 and str(exc) != "needs permission":  # it is only redrawing: keep the decks and try again at once
                        time.sleep(.08)
                        continue
                    self.screen_problem = str(exc)
                    with self.lock:
                        self.decks, self.playing, self.air = [], set(), {}
                    time.sleep(1.2)
                except Exception as exc:
                    self.screen_problem = "rekordbox could not be read just now."
                    self.log(f"read: {type(exc).__name__}: {exc}")
                    time.sleep(2)
            turn, looked = 0, time.monotonic()
            while self._run.is_set() and time.monotonic() - t < .06:  # in between, only what hands move, and the clocks
                turn, awake = turn + 1, bool(self.playing) or time.monotonic() - self._felt_at < 20
                time.sleep(.0035 if awake else .01)
                if self._busy.locked() or self.screen_problem:
                    continue
                try:
                    q = time.monotonic()
                    self._took_ms("between looks", looked)
                    looked = q
                    every = turn % 3 == 0  # the faders each time, knobs and clocks in turn, or each time while a knob is being turned
                    got = self.rb.levels(every or q - self._turned_at < .6)
                    if got:
                        self.levels(got, time.monotonic())
                    if every:
                        r = self.rb.clocks()
                        if r:
                            self.tick(r, time.monotonic())
                    self._took_ms("hands", q)
                except Exception:
                    break

    def _follow(self) -> None:
        while self._run.is_set():
            t = time.monotonic()
            time.sleep(.07 if t - self.list_seen < 2 or self.hands.moves and t - self.hands.moves[-1]["t"] < 5 else .2)
            t = time.monotonic()
            if self._busy.locked():
                continue
            try:
                if not self.rb.allowed():
                    self.list.problem = "needs permission"
                elif not may_look():
                    self.list.problem = "needs looking"
                else:
                    self.list.step(later=True)
                    self._took_ms("list", t)
                    continue
            except ScreenProblem as exc:
                self.list.problem = str(exc)
            except Exception as exc:
                if self.list.problem != "The list could not be read just now.":
                    self.log(f"list: {type(exc).__name__}: {exc}")
                self.list.problem = "The list could not be read just now."
            time.sleep(1.5)

    def _words(self) -> None:
        while self._run.is_set():
            if self.list.waiting.wait(.5):
                t = time.monotonic()
                try:
                    if self.list.words_waiting():
                        self._took_ms("words", t)
                except Exception as exc:
                    self.log(f"words: {type(exc).__name__}: {exc}")

    def _study(self) -> None:
        """Gets songs ready: those on the decks, and the one you are pointing at, so that its waves are there when you load it."""
        while self._run.is_set():
            time.sleep(.05)
            try:
                self._learn()
                row = self.list.rows.get(self.list.pick)
                if row and row["id"] and row["id"] not in self.scores:
                    self._learn([row["id"]])
            except Exception as exc:
                self.log(f"study: {type(exc).__name__}: {exc}")
                time.sleep(1)

    def _foresee(self) -> None:
        """Hands the room what is known about a song, and notes which songs to ask about."""
        while self._run.is_set():
            time.sleep(.5)
            try:
                self.look_ahead()
            except Exception as exc:
                self.log(f"foresee: {type(exc).__name__}: {exc}")

    def _ask_ahead(self) -> None:
        """Asks the AI about songs before they play. On its own, because an answer can take a minute."""
        while self._run.is_set():
            time.sleep(1)
            if self.foresight and self.ai_on:
                self.foresight.work(time.monotonic())

    def look_ahead(self) -> None:
        if not self.foresight:
            return
        with self.lock:
            songs = [self.song_of(d) for d in self.decks if d["loaded"]]
            main = dict(self.room.song)
        if main.get("title"):
            plan = self.foresight.of(main)
            with self.lock:
                if plan and self.room.song.get("title") == main["title"]:
                    self.room.foresee(plan)
        if not (self.ai_on and self.brain and self.brain.ready):
            return
        row = self.list.rows.get(self.list.pick)
        if row and row.get("id") and row["id"] in self.library.by_id:
            songs.insert(0, self.library.by_id[row["id"]])
        for s in songs:
            q = self.scores.get(s.get("id") or "")
            self.foresight.want(s, {"bpm": round(s.get("bpm") or 0), "genre": s.get("genre", ""), "parts": [n for _, n in q.parts][:16] if q else [], "drops": len(q.drops) if q else 0, "vocals": None})

    def _took_ms(self, what: str, since: float) -> None:
        x = self._times.setdefault(what, deque(maxlen=60))
        x.append((time.monotonic() - since) * 1000)

    @property
    def timing(self) -> dict:
        return {k: [round(sorted(v)[len(v) // 2], 1), round(max(v), 1), len(v)] for k, v in list(self._times.items())}

    def score(self, song_id: str) -> Score | None:
        """The song's own score. Worked out once, away from the lock, by the thread that reads the decks."""
        return self.scores.get(song_id)

    def _learn(self, want: list[str] | None = None) -> None:
        if want is None:
            with self.lock:
                want = [self.song_of(d)["id"] for d in self.decks if d["loaded"]]
        for i in want:
            if i and i not in self.scores:
                if len(self.scores) > 24:
                    self.scores.clear()
                d = self.library.detail(i)
                try:
                    self.scores[i] = Score(d) if d["low"] else None
                except Exception as exc:
                    self.scores[i] = None
                    self.log(f"score: {type(exc).__name__}: {exc}")

    def _lie(self, parts: list[tuple], dt: float) -> None:
        """Do the beats of two songs fall together, and do their phrases? Followed over a second or two, so that one odd reading means nothing."""
        two = sorted((p for p in parts if p[0] > .22), key=lambda p: p[4])
        pair = tuple(p[4] for p in two)
        if pair != self._pair:
            self._pair, self._gap, self._phrase = pair, 0j, 0j
        if len(two) != 2:
            return
        (_, xa, _, va, _, sa, ta), (_, xb, _, vb, _, sb, tb) = two
        f, g = sa.beats_in(ta), sb.beats_in(tb)
        if f is None or g is None or abs(xa["bpm"] * va / (xb["bpm"] * vb) - 1) > .03:  # half and double time are not compared
            self._gap = self._phrase = 0j
            return
        turn = lambda v: complex(np.cos(2 * np.pi * v), np.sin(2 * np.pi * v))
        k = min(1.0, dt * 1.2)
        self._gap += (turn(g[0] - f[0]) - self._gap) * k
        p, q = sa.bars_in(ta), sb.bars_in(tb)
        if p is not None and q is not None:
            self._phrase += (turn((q - p) / 8) - self._phrase) * k
        self._beat_ms = 60000 / (xa["bpm"] * va)

    def fit(self) -> dict:
        """How far the beats of the two songs are apart in thousandths of a second, and how many bars their phrases are."""
        if len(self._pair) != 2 or abs(self._gap) < .6:
            return {}
        out = {"ms": round(float(np.angle(self._gap)) / (2 * np.pi) * self._beat_ms)}
        if abs(self._phrase) > .6:
            out["bars"] = round(float(np.angle(self._phrase)) / (2 * np.pi) * 8, 1)
        return out

    def _by_score(self, now: float, dt: float = .05) -> tuple[dict, list[dict]] | None:
        parts = []
        for d in self.decks:
            a, c = self.air.get(d["no"], 0), self.clock.get(d["no"])
            sc = self.scores.get(self.song_of(d)["id"]) if d["loaded"] else None
            if sc is None or c is None or not c["on"]:
                continue
            t = c["at"] + (now - c["t"]) * c["speed"]
            cross = sc.crossed(c.get("was", t), t) if 0 < t - c.get("was", t) < 1.5 else None
            c["was"] = t
            if a > .05:
                x, g = sc.at(t), self.eq.get(d["no"], NEUTRAL)
                x = {**x, "bass": min(1.0, x["bass"] * g["low"]), "mid": min(1.0, x["mid"] * g["mid"]), "treble": min(1.0, x["treble"] * g["high"]), "energy": min(1.0, x["energy"] * (.3 + .45 * g["low"] + .15 * g["mid"] + .1 * g["high"]))}
                parts.append((a, x, cross, c["speed"], d["no"], sc, t))
                if cross and a > .3:
                    self._hits[d["no"]] = now
        if not parts:
            return None
        # with two songs up, people follow the one where something is happening
        lead = max(parts, key=lambda p: p[0] + .12 * (p[1]["section"] in ("build", "drop")) + .05 * (p[4] == self._main))
        a, x, cross, speed = lead[:4]
        out = dict(x)
        for b, y, *_ in parts:
            for k in ("bass", "mid", "treble", "energy"):
                out[k] = max(out[k] * (a if y is x else 1), y[k] * b)
        out["bpm"] = round(x["bpm"] * speed, 1)
        if x["next_drop"] is not None:
            out["next_drop"] = round(x["next_drop"] / speed, 3)
        at = lead[5].beats_in(lead[6])
        out["count"] = at[1] if at else None
        moments = [cross] if cross and a > .4 else []
        if moments and (lead[4] != self._main and self._main or self._took[0] == lead[4] and now - self._took[1] < 20):
            moments = [{**cross, "swap": True}]  # the new song came in with its drop
        both = [t for t in self._hits.values() if now - t < 2.5 * 60 / max(60, out["bpm"])]
        if len(both) > 1:
            self._hits.clear()
            moments = [{"kind": "drop", "power": 1.0, "double": True}]
        self._lie(parts, dt)
        # what you make of it with your hands
        beat, no = 60 / max(60, out["bpm"]), lead[4]
        loop = self._loop(next(d for d in self.decks if d["no"] == no))
        heard = max(self.eq.get(p[4], NEUTRAL)["low"] for p in parts if p[0] > .3 or p is lead)  # handing the bass to the other song is not taking it out
        made = self.tease.step(dt, beat, heard, float(lead[5].kick[min(len(lead[5].kick) - 1, int(lead[6] * lead[5].rate))]), loop)
        if made and not moments and not (out.get("next_drop") is not None and out["next_drop"] < 4 * beat):
            moments = [made]
        if loop:
            out["next_drop"] = None  # it goes round and round, so the drop is not coming yet
            if out["section"] == "build":
                out["section"], out["build"] = "groove", 0.0
        if self.tease.tension > max(.12, out["build"]) and out["section"] != "drop" or self.tease.tension > .3:
            out["section"], out["build"] = "build", round(min(.92, self.tease.tension), 2)
        bass = self.basses.step(dt, beat, {p[4]: min(1.0, p[0] * 1.2) * self.eq.get(p[4], NEUTRAL)["low"] for p in parts if p[0] > .22})
        if bass:
            moments.append(bass)
        if out["section"] != self._section:
            if out["section"] in ("build", "breakdown"):
                moments.append({"kind": out["section"], "power": .5})
            self._section = out["section"]
        return out, moments

    def step(self, dt: float) -> None:
        with self.lock, self.sound.lock:
            quiet = self.sound.kind and time.monotonic() - self.sound.last > 1.5
            ear = self.ear.snapshot()
            moments = []
            while self.ear.events:
                moments.append(self.ear.events.popleft())
        with self.lock:
            self._mix(time.monotonic())
            self._recognise()
            told = self._by_score(time.monotonic(), dt)
        self.exact = told is not None
        if told is not None:
            x, known = told
            heard = bool(self.sound.kind) and not quiet
            if heard and ear["section"] == "silence" and ear["t"] > 3:
                pass  # the decks run but nothing comes out: trust the ears
            else:
                loud = {k: ear[k] for k in ("bass", "mid", "treble", "energy")} if heard else {}
                if loud:  # the ears know about your EQ and effects, the score about what is coming
                    loud["energy"] = round(.5 * loud["energy"] + .5 * x["energy"], 3)
                ear = {**ear, **{k: x[k] for k in ("bass", "mid", "treble", "energy", "phase", "bpm", "build", "section", "next_drop", "count", "part")}, **loud, "sure": 1.0}
                moments = [m for m in moments if m["kind"] in ("silence", "music")] + known
        elif quiet or not self.sound.kind:  # no sound is arriving at all: go by the decks
            going = bool(self.air and max(self.air.values()) > .12)
            ear = {**ear, "section": "groove" if going else "silence", "energy": .5 if going else 0.0, "bass": 0.0, "mid": 0.0, "treble": 0.0, "bpm": self.ear.hint}
        with self.lock:
            fresh = [m for m in self.hands.moves if m["t"] > self._moves]
            if fresh:
                self._moves = fresh[-1]["t"]
                for m in fresh:
                    if m["what"] in ("scratch", "effect", "browse", "load", "pad"):
                        self.room._emit("move", what=m["what"], deck=m["deck"])
            two = blend(self.decks, self.air)
            self.room.step(dt, ear, moments, {"blend": {**two, **(self.fit() if told is not None else {})} if two else None})
            self.room.hands = bool(self.flx4.connected)
            self.night.step(dt, self.room, ear)
            self.now = ear
            if ear["section"] != "silence":
                self._heard_for += dt

    _look: object = None
    now: dict = {"t": 0, "bass": 0, "mid": 0, "treble": 0, "energy": 0, "bpm": 0, "sure": 0, "phase": 0, "build": 0, "section": "silence"}

    def _recognise(self) -> None:
        for d in self.decks:
            if d["no"] == self._main or not .15 < self.air.get(d["no"], 0) or not self._main:
                continue
            s = self.song_of(d)
            if s["title"] != self._hinted and s["title"] != self.room.song.get("title"):
                self._hinted = s["title"]
                if self.memory.of(s, self.room.night) == "favourite":
                    self.room.spots(called(s["title"]))

    def wait_step(self, seen: int, longest: float = .06) -> int:
        with self._stepped:
            self._stepped.wait_for(lambda: self.steps != seen, longest)
            return self.steps

    def _party(self) -> None:
        last = time.monotonic()
        while self._run.is_set():
            self.nudge.wait(.045)
            self.nudge.clear()
            rest = .008 - (time.monotonic() - last)
            if rest > 0:  # a fader sends hundreds of messages
                time.sleep(rest)
            t = time.monotonic()
            try:
                self.step(min(.5, t - last))
            except Exception as exc:
                self.log(f"step: {type(exc).__name__}: {exc}")
            last = t
            with self._stepped:
                self.steps += 1
                self._stepped.notify_all()

    def keep_listening(self, now: float) -> None:
        """Start again when rekordbox opens later, or when the controller is plugged in or pulled out."""
        s = self.sound
        if not self.want_sound or now - self._tried < 6:
            return
        gone = s.kind == "rekordbox" and now - s.last > 6 and bool(self.playing)  # a deck plays, and nothing arrives
        moved = s.kind == "rekordbox" and bool(self.flx4.connected) != ("ddj" in s.detail.lower()) and self._cable != bool(self.flx4.connected)
        if not s.kind or gone or moved:
            self._tried, self._cable = now, bool(self.flx4.connected)
            s.start(self.want_sound)

    _cable: bool | None = None

    def _think(self) -> None:
        while self._run.is_set():
            time.sleep(1)
            try:
                self.keep_listening(time.monotonic())
            except Exception as exc:
                self.log(f"listen: {type(exc).__name__}: {exc}")
            if self.sky:
                try:
                    self.sky.fresh()
                except Exception:
                    pass
            if not (self.brain and self.ai_on and self.sound.kind) or self.now["section"] == "silence" or self._heard_for < 10 or time.monotonic() - self.ai_at < 28:
                continue
            self.ai_at = time.monotonic()
            self.ask()

    def ask(self) -> None:
        import random
        from .people import PEOPLE
        with self.lock:
            some = sorted(random.sample(PEOPLE, 7), key=lambda p: -abs(self.room.feel[p["id"]] - 50))[:3]
            people = [{**p, "feel": self.room.feel[p["id"]]} for p in some]
            s, n = self.room.song, self.now
            strict = self.room.strict
            about = f"Tempo about {round(s.get('bpm') or n['bpm'])} BPM. " + (f"Tagged {s['genre']}. " if s.get("genre") else "") + f"Part of the song: {n['section']}. The room is {'going wild' if self.room.hype > 75 else 'warm' if self.room.hype > 45 else 'hard to please'}."
            title = s.get("title")
            place = self.room.place["name"]
        try:
            got = self.brain.listen(self.sound.recent(10), {"place": place, "about": about, "strict": strict}, people)
            self.ai_problem = ""
        except Exception as exc:
            self.ai_problem = str(exc) if type(exc).__name__ == "BrainProblem" else "The AI could not listen just now."
            return
        with self.lock:
            if self.room.song.get("title") == title:  # the answer is about a song that is still playing
                self.room.ai_heard(got)

    def start(self) -> None:
        self._run.set()
        self._felt_at = time.monotonic() + 10  # quick from the start
        try:
            self.rb.warm()
        except Exception as exc:
            self.log(f"warm: {type(exc).__name__}: {exc}")
        for f in (self._watch, self._party, self._think, self._follow, self._words, self._study, self._foresee, self._ask_ahead):
            threading.Thread(target=f, daemon=True, name=f.__name__).start()

    def stop(self) -> None:
        self._run.clear()
        self.sound.stop()

    def load(self, song: dict, deck: int | None) -> None:
        q, n = self.library.words_to_find(song)
        with self._busy:
            self.rb.load(song["title"], q, n, deck)

    def load_row(self, no: int, deck: int | None) -> None:
        row = self.list.rows.get(no)
        if not row:
            raise ScreenProblem("That song is not in the open list any more.")
        with self._busy:
            self.rb.load_row(no, row["shown"], deck)

    def new_set(self) -> dict:
        with self.lock:
            self.room._remember()
            old = self.room.recap()
            venue = self.room.venue
            strict, self.room = self.room.strict, Room(venue)
            self.room.memory = self.memory
            self.room.strict = strict
            old["fans"], old["done"] = int(self.night.won), len(self.night.done)
            self.night = Night(self.night.fans)
            self._main = 0
            return old


__all__ = ["Show", "VENUES", "on_air", "blend"]
