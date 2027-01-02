"""A song's own score, worked out from rekordbox's analysis: how loud it is at every moment, its beats, and where it drops.

With this the crowd is on the beat and knows a drop is coming, even when the app is not allowed to listen.
"""

from __future__ import annotations

from bisect import bisect_right

import numpy as np


def _soft(x: np.ndarray, n: int) -> np.ndarray:
    n = max(1, int(n))
    c = np.cumsum(np.concatenate([[0.0], x]))
    i = np.arange(len(x))
    a, b = np.maximum(0, i - n // 2), np.minimum(len(x), i + n - n // 2)
    return (c[b] - c[a]) / np.maximum(1, b - a)


class Score:
    def __init__(self, d: dict):
        band = lambda k: (np.frombuffer(d[k].encode(), np.uint8).astype(np.float32) - 48) / d.get("top", 15)
        self.rate, self.low, self.mid, self.high = d["rate"], band("low"), band("mid"), band("high")
        self.beats, self.ones = d["beats"], d["ones"]
        n = len(self.low)
        self.secs = n / self.rate
        beat = (self.beats[-1] - self.beats[0]) / (len(self.beats) - 1) / 1000 if len(self.beats) > 8 else .5
        self.beat = min(1.5, max(.25, beat))
        # how full the song is, over two beats, against its own quiet and loud parts
        loud = _soft(self.low * .5 + self.mid * .3 + self.high * .2, 2 * self.beat * self.rate)
        lo, hi = np.percentile(loud, 6), np.percentile(loud, 94)
        self.energy = np.clip((loud - lo) / max(.05, hi - lo), 0, 1) * .85 + .1 if n else loud
        kick = _soft(np.maximum.reduce([np.roll(self.low, k) for k in range(max(1, int(self.beat * self.rate)))]) if n else self.low, 4 * self.beat * self.rate)
        full = max(.08, float(np.percentile(kick, 88))) if n else 1
        self.kick = np.clip(kick / full, 0, 1.2)
        self.parts = [(float(a), str(b)) for a, b in d.get("parts") or []]
        self.drops = self._named(self._find())
        self.leads = [self._lead(a) for a, _ in self.drops]
        self.runs = [self._run(a) for a, _ in self.drops]

    def _find(self) -> list[tuple[float, float]]:
        """(second, power) of every place where the bass comes back after being away for at least four bars."""
        out, bar, r = [], 4 * self.beat, self.rate
        n, step = len(self.kick), max(1, int(self.beat * self.rate))
        k = self.kick * .6 + self.energy * .4
        for i in range(int(4 * bar * r), n - int(2 * bar * r), step):
            before, after = float(np.mean(k[i - int(2.5 * bar * r):i - int(.4 * bar * r)])), float(np.mean(k[i + int(.5 * bar * r):i + int(2 * bar * r)]))
            jump = after - before
            if jump > .3 and after > .68:
                at = i / r
                if self.ones:  # a drop falls on the first beat of a bar
                    j = min(range(max(0, bisect_right(self.ones, at * 1000) - 2), min(len(self.ones), bisect_right(self.ones, at * 1000) + 2)), key=lambda j: abs(self.ones[j] / 1000 - at), default=None)
                    at = self.ones[j] / 1000 if j is not None else at
                if out and at - out[-1][0] < 6 * bar:
                    if jump > out[-1][2]:
                        out[-1] = (at, 0, jump)
                else:
                    out.append((at, 0, jump))
        return [(round(a, 3), round(min(1.0, .35 + j * 1.05), 2)) for a, _, j in out]

    def _part(self, t: float) -> int:
        return bisect_right([a for a, _ in self.parts], t + .02) - 1

    def _named(self, found: list[tuple[float, float]]) -> list[tuple[float, float]]:
        """rekordbox marks where each chorus starts: put drops exactly there, and add the ones that come in without a long quiet part."""
        bar, r, k = 4 * self.beat, self.rate, self.kick * .5 + self.energy * .5
        out = list(found)
        for i, (at, name) in enumerate(self.parts):
            if name != "Chorus" or at < 4 * bar or at > self.secs - 4 * bar:
                continue
            near = [q for q in out if abs(q[0] - at) <= 2.1 * bar]
            before, after = k[int((at - 2.5 * bar) * r):int((at - .3 * bar) * r)], k[int((at + .3 * bar) * r):int((at + 2.5 * bar) * r)]
            jump = float(after.mean() - before.mean()) if len(before) and len(after) else 0.0
            if near:
                out = [q for q in out if q not in near] + [(round(at, 3), max(q[1] for q in near))]
            elif jump > .14 and after.mean() > .55:
                out.append((round(at, 3), round(min(1.0, .35 + jump * 1.05), 2)))
        if self.parts:
            starts = [a for a, _ in self.parts]
            out = [q if any(abs(q[0] - a) < .05 and n == "Chorus" for a, n in self.parts) else (round(min(starts, key=lambda a: abs(a - q[0])), 3) if min(abs(a - q[0]) for a in starts) < 1.1 * bar else q[0], round(q[1] * .8, 2)) for q in out]
        keep: list[tuple[float, float]] = []
        for q in sorted(out):
            if keep and q[0] - keep[-1][0] < 6 * bar:
                if q[1] > keep[-1][1]:
                    keep[-1] = q
            else:
                keep.append(q)
        return keep

    def _lead(self, at: float) -> float:
        """How many seconds the tension builds before a drop: the rising part before it, or the last six bars."""
        short, i = 24 * self.beat, self._part(at - .1)
        if i >= 0 and self.parts[i][1] in ("Up", "Bridge"):
            a = self.parts[i][0]
            calm = self.kick[int(a * self.rate):int(at * self.rate)]
            if len(calm) and float(calm.mean()) < .62:
                return min(32 * self.beat, max(8 * self.beat, at - a))
        return short

    def _run(self, at: float) -> float:
        i = self._part(at + .1)
        end = self.parts[i + 1][0] if 0 <= i < len(self.parts) - 1 and self.parts[i][1] == "Chorus" else 0
        return min(64 * self.beat, max(32 * self.beat, end - at))

    def beats_in(self, t: float) -> tuple[float, int] | None:
        ms, j = t * 1000, bisect_right(self.beats, t * 1000)
        if not 0 < j < len(self.beats):
            return None
        o = bisect_right(self.ones, self.beats[j - 1] + 5)
        n = (j - 1 - bisect_right(self.beats, self.ones[o - 1] - 5)) % 4 if o else (j - 1) % 4
        return (ms - self.beats[j - 1]) / max(1, self.beats[j] - self.beats[j - 1]), n

    def bars_in(self, t: float) -> float | None:
        """How many bars into its part the song is. Songs mixed on the phrase agree about this, in steps of eight."""
        if not self.ones:
            return None
        i = self._part(t)
        a = self.parts[i][0] if i >= 0 else self.ones[0] / 1000
        return (t - a) / (4 * self.beat)

    def at(self, t: float) -> dict:
        i = min(len(self.low) - 1, max(0, int(t * self.rate)))
        nxt, lead = next(((d, l) for d, l in zip(self.drops, self.leads) if d[0] > t), (None, 16 * self.beat))
        last, run = next(((d, r) for d, r in reversed(list(zip(self.drops, self.runs))) if d[0] <= t), (None, 0.0))
        k, e = float(self.kick[i]), float(self.energy[i])
        wait = nxt[0] - t if nxt else 99
        build = max(0.02, 1 - wait / lead) if wait < lead and (not last or t - last[0] > 8 * self.beat) else 0.0
        section = "build" if build > 0 else "drop" if last and t - last[0] < run and k > .5 else "breakdown" if k < .34 and t > 12 and self.secs - t > 8 else "groove"
        if section == "build":
            e = max(e, .3 + .4 * build)
        ms, j = t * 1000, bisect_right(self.beats, t * 1000)
        phase = 0.0
        if 0 < j < len(self.beats):
            phase = (ms - self.beats[j - 1]) / max(1, self.beats[j] - self.beats[j - 1])
        elif self.beats:
            phase = ((ms - self.beats[0]) / 1000 / self.beat) % 1
        return {"bass": float(self.low[i]), "mid": float(self.mid[i]), "treble": float(self.high[i]), "energy": round(e, 3), "phase": round(float(phase), 3), "bpm": round(60 / self.beat, 2), "build": round(build, 2), "section": section,
                "part": self.parts[self._part(t)][1] if self.parts and self._part(t) >= 0 else "", "next_drop": round(wait, 3) if nxt else None, "power": last[1] if last else 0.0}

    def crossed(self, a: float, b: float) -> dict | None:
        return next(({"kind": "drop", "power": p} for s, p in self.drops if a < s <= b), None)
