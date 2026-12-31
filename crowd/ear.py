"""Hears the music: loudness, bass, beat, build-ups, drops and silence, from raw sound, with no internet and no AI.

Everything is measured against what this song and this set have sounded like so far, so a quiet laptop and a loud club both work.
"""

from __future__ import annotations

import math
from collections import deque

import numpy as np

RATE = 22050  # plenty for beat and energy; sound is brought down to this first
HOP, SIZE = 256, 1024
FPS = RATE / HOP  # about 86 looks a second
QUIET = 10 ** (-66 / 20)


class Ear:
    def __init__(self, rate: int = 44100):
        self.t = 0.0
        self.rate_in = rate
        self._rest = np.zeros(0, np.float32)
        self._buf = np.zeros(SIZE, np.float32)
        self._win = np.hanning(SIZE).astype(np.float32)
        f = np.fft.rfftfreq(SIZE, 1 / RATE)
        self._bands = [(f >= lo) & (f < hi) for lo, hi in ((25, 130), (130, 2200), (2200, 10500))]
        self._last = np.zeros(len(f), np.float32)
        self._peak = np.full(3, 1e-4)
        self._loud_peak = 1e-3
        self.level = np.zeros(3)  # bass, middle, treble: 0 to 1 against this set's own peaks
        self.energy = 0.0
        self.rms = 0.0
        self._flux = deque(maxlen=int(FPS * 12))  # how much each look differs from the one before, in the bass and overall
        self._hist = deque(maxlen=int(FPS * 40))  # (bass, middle, treble, loudness), smoothed
        self._smooth = np.zeros(4)
        self.bpm = 0.0
        self.sure = 0.0  # how clear the beat is, 0 to 1
        self.phase = 0.0
        self.hint = 0.0  # the tempo rekordbox shows, when known
        self._looks = 0
        self._low_since: float | None = None
        self._quiet_since: float | None = 0.0
        self._last_drop = -99.0
        self.build = 0.0
        self.section = "silence"  # silence, groove, breakdown, build, drop
        self.events: deque = deque(maxlen=50)
        self.heard = 0.0  # seconds of real music so far

    def feed(self, x: np.ndarray, rate: int | None = None) -> None:
        x = np.asarray(x, np.float32)
        if x.ndim == 2:
            x = x.mean(axis=1)
        rate = rate or self.rate_in
        if rate != RATE:
            x = self._down(x, rate)
        x = np.concatenate((self._rest, x))
        n = len(x) // HOP
        for i in range(n):
            self._look(x[i * HOP:(i + 1) * HOP])
        self._rest = x[n * HOP:]

    def _down(self, x: np.ndarray, rate: int) -> np.ndarray:
        step = rate / RATE
        if abs(step - 2) < 1e-6:
            x = x[:len(x) // 2 * 2]
            return (x[0::2] + x[1::2]) / 2
        if not len(x):
            return x
        k = max(1, int(step))
        y = np.convolve(x, np.ones(k, np.float32) / k, "same") if k > 1 else x
        return np.interp(np.arange(0, len(x) - 1e-6, step), np.arange(len(x)), y).astype(np.float32)

    def _look(self, hop: np.ndarray) -> None:
        self.t += HOP / RATE
        self._looks += 1
        self._buf = np.concatenate((self._buf[HOP:], hop))
        self.rms = float(np.sqrt(np.mean(self._buf ** 2)))
        fall = math.exp(-1 / (FPS * 45))
        self._loud_peak = max(self.rms, self._loud_peak * fall, 8e-4)
        spec = np.abs(np.fft.rfft(self._buf * self._win)).astype(np.float32) * (.25 / self._loud_peak)  # as if every set were equally loud
        raw = np.array([float(np.sqrt(np.mean(spec[b] ** 2))) for b in self._bands])
        comp = np.log1p(spec * 8)
        rise = np.maximum(comp - self._last, 0)
        self._last = comp
        self._flux.append(float(rise[self._bands[0]].mean() * 1.6 + rise[self._bands[1]].mean() * .5 + rise[self._bands[2]].mean() * .4))
        self._peak = np.maximum(np.maximum(raw, self._peak * fall), .05)
        now = raw / self._peak
        self.level += (now - self.level) * np.where(now > self.level, .55, .12)
        self._smooth += (np.array([*now, self.rms / self._loud_peak]) - self._smooth) * .035  # over about a third of a second
        self._hist.append(self._smooth.copy())
        self._tick_phase()
        if self._looks % 43 == 0:
            self._tempo()
        if self._looks % 8 == 0:
            self._sections()

    def _tick_phase(self) -> None:
        if not self.bpm:
            return
        self.phase = (self.phase + self.bpm / 60 / FPS) % 1
        if len(self._flux) > 60:  # lean toward the hits that are really there
            recent = np.fromiter((self._flux[i] for i in range(-43, 0)), float, 43)
            if self._flux[-2] > recent.mean() + 1.8 * recent.std() and self._flux[-2] >= self._flux[-1] and self._flux[-2] >= self._flux[-3]:
                off = (self.phase + .5) % 1 - .5
                if abs(off) < .22:
                    self.phase = (self.phase - off * .12) % 1

    def _tempo(self) -> None:
        if self.section == "silence" or len(self._flux) < FPS * 4:
            self.sure *= .8
            return
        f = np.array(self._flux)
        f = f - np.convolve(f, np.ones(31) / 31, "same")
        f[f < 0] = 0
        n = len(f)
        spec = np.fft.rfft(f - f.mean(), 2 * n)
        ac = np.fft.irfft(spec * np.conj(spec))[:n]
        if ac[0] <= 0:
            return
        ac = ac / ac[0] * n / np.maximum(n - np.arange(n), n / 3)
        bpms = np.arange(72, 180, .25)
        lag = 60 * FPS / bpms
        at = lambda k: np.interp(lag * k, np.arange(n), ac, right=0)
        score = at(1) + .6 * at(2) + .4 * at(4) + .25 * at(.5)
        score *= np.exp(-.5 * (np.log2(bpms / (self.hint or 128)) / (.05 if self.hint else .55)) ** 2)
        k = int(score.argmax())
        faster = bpms[k] * 1.5
        if not self.hint and faster < 180 and np.interp(60 * FPS / faster, np.arange(n), ac) > .85 * at(1)[k]:  # three beats heard as two
            k = int(np.abs(bpms - faster).argmin())
        clear = float(np.clip(at(1)[k] * 1.6, 0, 1))
        self.sure += (clear - self.sure) * .3
        best = float(bpms[k])
        if not self.bpm or abs(best - self.bpm) / self.bpm > .03:
            self._odd = getattr(self, "_odd", 0) + 1
            if not self.bpm or self._odd >= 3:  # a new tempo has to last
                self.bpm, self._odd = best, 0
                self._align()
        else:
            self.bpm += (best - self.bpm) * .25
            self._odd = 0
            if self._looks % 344 == 0:
                self._align(gentle=True)

    def _align(self, gentle: bool = False) -> None:
        n = min(len(self._flux), int(FPS * 6))
        f = np.fromiter((self._flux[i] for i in range(-n, 0)), float, n)
        step = 60 * FPS / self.bpm
        ago = np.arange(n - 1, -1, -1)
        ang = 2 * np.pi * (ago / step)
        w = np.maximum(f - f.mean(), 0)
        phase = float(np.angle(np.sum(w * np.exp(1j * ang))) / (2 * np.pi)) % 1
        if gentle:
            off = (phase - self.phase + .5) % 1 - .5
            self.phase = (self.phase + off * .3) % 1
        else:
            self.phase = phase

    def _sections(self) -> None:
        if self.rms < max(QUIET, self._loud_peak * .02):
            self._quiet_since = self.t if self._quiet_since is None else self._quiet_since
            if self.t - self._quiet_since > 1.1 and self.section != "silence":
                if self.heard > 3:
                    self._say("silence", 1.0)
                self.section, self.build, self._low_since = "silence", 0.0, None
            if self.section == "silence":
                self.energy *= .9
                return
        else:
            if self._quiet_since is not None and self.section == "silence":
                self.section = "groove"
                self._say("music", 1.0)
            self._quiet_since = None
        self.heard += 8 / FPS
        h = np.array(self._hist)
        bass, mid, top, loud = self._smooth
        long = h[-int(FPS * 25):]
        full = float(np.percentile(long[:, 0], 85))  # what the bass is like when it is really there
        target = .5 * loud + .3 * bass + .2 * top
        self.energy += (float(np.clip(target * 1.15, 0, 1)) - self.energy) * .08
        if len(h) < FPS * 4:
            return
        low = bass < full * .5 and full > .12
        if low and self._low_since is None:
            self._low_since = self.t
        away = self.t - self._low_since if self._low_since is not None else 0.0
        # rising: treble, middle and loudness climbing over the last few seconds while the bass is held back
        w = int(FPS * 4)
        a, b = h[-w:-w // 2].mean(axis=0), h[-w // 2:].mean(axis=0)
        climb = float((b[2] - a[2]) * 1.6 + (b[1] - a[1]) + (b[3] - a[3]))
        want = float(np.clip(climb * 5 + (away > 6) * .15, 0, 1)) if away > 1.5 else 0.0
        self.build += (want - self.build) * (.14 if want > self.build else .05)
        if not low and self._low_since is not None:
            if away >= 1.6 and bass > full * .72 and self.t - self._last_drop > 7:
                power = float(np.clip(.35 + away / 24 + self.build * .5, 0, 1))
                self._last_drop, self.section = self.t, "drop"
                self._say("drop", power)
                self.build, self._low_since = 0.0, None
                return
            if bass > full * .72:
                self._low_since = None
        if self.section == "drop" and self.t - self._last_drop < 8:
            return
        was = self.section
        if away > 2.5 and self.build > .35:
            self.section = "build"
        elif away > 3.5:
            self.section = "breakdown"
        elif self._low_since is None:
            self.section = "groove"
        if self.section != was and self.section in ("build", "breakdown"):
            self._say(self.section, self.build)

    def _say(self, kind: str, power: float) -> None:
        self.events.append({"kind": kind, "power": round(power, 2), "t": round(self.t, 2)})

    def new_song(self) -> None:
        self._low_since = None

    def snapshot(self) -> dict:
        b, m, t = (round(float(v), 3) for v in np.clip(self.level, 0, 1))
        return {"t": round(self.t, 3), "bass": b, "mid": m, "treble": t, "energy": round(self.energy, 3), "bpm": round(self.bpm, 1), "sure": round(self.sure, 2),
                "phase": round(self.phase, 3), "build": round(self.build, 2), "section": self.section}
