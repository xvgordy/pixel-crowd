"""What your hands do to the sound: faders and EQ the moment they move, and the drops you build yourself."""

from __future__ import annotations

NEUTRAL = {"low": 1.0, "mid": 1.0, "high": 1.0}


def gain(db: float) -> float:
    return 0.0 if db <= -25 else min(1.5, 10 ** (db / 20))


def turned(v: float) -> float:
    return (v - .504) * 52 if v < .5 else (v - .504) * 12


def eq_of(knobs: list, midi: dict | None = None) -> dict[str, float]:
    """How much of the bass, the middle and the treble gets through. `knobs` are the names and decibels rekordbox shows.
    The same three knobs can also turn vocals, instruments and drums, and the names tell which it is."""
    db = {n[:4]: v for n, v in knobs}
    if "VOCA" in db or "DRUM" in db:
        g = {n: gain(db.get(n, 0)) for n in ("VOCA", "INST", "DRUM")}
        return {"low": .7 * g["DRUM"] + .3 * g["INST"], "mid": .5 * g["VOCA"] + .5 * g["INST"], "high": .6 * g["DRUM"] + .4 * g["INST"]}
    shown = {"low": db.get("LOW"), "mid": db.get("MID"), "high": db.get("HIGH", db.get("HI"))}
    return {b: gain(midi[b]) if midi and b in midi else 1.0 if v is None else gain(v) for b, v in shown.items()}


def newest(shown: float | None, moved: tuple[float, float] | None, now: float, near: float = .06) -> float | None:
    """The controller's own value while you are moving it. When rekordbox has shown something else for a second, rekordbox is right."""
    if moved is None:
        return shown
    v, at = moved
    return v if shown is None or now - at < 1.0 or abs(v - shown) <= near else shown


class Tease:
    """Notices when you wind the room up by hand: the bass taken out, or a loop getting shorter and shorter. Letting go is a drop."""

    def __init__(self):
        self.out = 0.0  # beats without bass
        self.loop: float | None = None
        self.shrunk = 0  # how often the loop has got shorter
        self.tension = 0.0
        self._loop_gone = 0.0

    def step(self, dt: float, beat: float, low: float, kick: float, loop: float | None) -> dict | None:
        """`low` is how much bass gets through, `kick` how much the song has here, `loop` its length in beats. Returns the drop you made, if you just did."""
        beats, made = dt / max(.2, beat), None
        full = kick > .35
        if low < .3 and (full or self.out):
            self.out += beats
        elif self.out:
            if low > .65:
                if self.out >= 4 and full:
                    made = min(1.0, .4 + self.out / 40 + .15 * self.shrunk)
                self.out = 0.0
        if loop:
            self._loop_gone = 0.0
            if self.loop and loop < self.loop * .75:
                self.shrunk += 1
            elif self.loop and loop > self.loop * 1.3:
                self.shrunk = 0
            self.loop = loop
        elif self.loop:
            self._loop_gone += beats
            if self._loop_gone > .4:  # a loop's lamp may blink for a moment
                if self.shrunk >= 2 and low > .5:
                    made = max(made or 0.0, min(1.0, .4 + .15 * self.shrunk))
                self.loop, self.shrunk = None, 0
        want = max(0.0 if self.out < 2 else min(1.0, .15 + self.out / 18) if self.out < 64 else 0.0, min(.95, .3 + .2 * self.shrunk) if self.shrunk else 0.0)
        self.tension += (want - self.tension) * min(1.0, dt * (5 if want > self.tension else 2.5))
        if made is not None:
            self.tension = 0.0
            return {"kind": "drop", "power": round(made, 2), "made": True}
        return None


class Basses:
    """Two songs at once: whose bass do they hear? A clean hand-over is the mark of a good mix, and two at a time is mud."""

    def __init__(self):
        self.has = 0
        self.both, self.told, self._since = 0.0, False, 99.0

    def step(self, dt: float, beat: float, lows: dict[int, float]) -> dict | None:
        beats = dt / max(.2, beat)
        if len(lows) != 2:
            self.has = next(iter(lows)) if len(lows) == 1 else 0
            self.both, self.told, self._since = 0.0, False, 99.0
            return None
        self._since += beats
        (a, x), (b, y) = sorted(lows.items())
        now = a if x > .5 and y < .28 else b if y > .5 and x < .28 else 0
        if now and now != self.has:
            was, self.has = self.has, now
            if was and self._since < 3:  # both changed within a few beats: done on purpose
                self.both = 0.0
                return {"kind": "bass swap", "power": .6}
        if now:
            self._since = 0.0
        self.both = self.both + beats if x > .7 and y > .7 else max(0.0, self.both - 2 * beats)
        if self.both > 16 and not self.told:
            self.told = True
            return {"kind": "mud", "power": .4}
        return None
