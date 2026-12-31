"""Makes simple dance music out of nothing, to practise with and to test the crowd's ears."""

from __future__ import annotations

import numpy as np

SR = 44100


def _env(n: int, decay: float) -> np.ndarray:
    return np.exp(-np.arange(n) / (SR * decay)).astype(np.float32)


def kick() -> np.ndarray:
    n = int(SR * .28)
    f = 48 + 130 * np.exp(-np.arange(n) / (SR * .025))
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, .1)).astype(np.float32)


def section(kind: str, bpm: float, bars: int, root: float = 55.0, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    beat = int(SR * 60 / bpm)
    n = beat * 4 * bars
    out = np.zeros(n + SR, np.float32)
    k, hat_n, clap_n = kick(), int(SR * .05), int(SR * .16)
    noise = rng.standard_normal(SR).astype(np.float32)
    bright = np.diff(noise, prepend=0)
    scale = [0, 3, 7, 10, 12]
    for b in range(bars * 4):
        i, where = b * beat, b / (bars * 4)
        if kind in ("groove", "drop", "intro"):
            out[i:i + len(k)] += k * (.95 if kind != "intro" else .7)
        if kind in ("groove", "drop"):
            j = i + beat // 2
            m = beat // 2 - 200
            f = root * 2 ** ([0, 0, 3, -2][b // 4 % 4] / 12)
            out[j:j + m] += (.55 if kind == "drop" else .4) * np.sign(np.sin(2 * np.pi * f * np.arange(m) / SR)) * _env(m, .16) * .7
            if b % 2:
                out[i:i + clap_n] += .32 * noise[:clap_n] * _env(clap_n, .05)
        if kind != "breakdown":
            j = i + beat // 2
            out[j:j + hat_n] += .22 * bright[:hat_n] * _env(hat_n, .015)
        if kind in ("breakdown", "build", "drop"):
            m = beat
            for note in scale[:3]:
                f = root * 8 * 2 ** ((note + [0, -4, 3, -2][b // 4 % 4]) / 12)
                out[i:i + m] += (.05 + .05 * (kind == "build") * where) * np.sin(2 * np.pi * f * np.arange(m) / SR).astype(np.float32)
        if kind == "build":
            hits = 1 if where < .5 else 2 if where < .75 else 4
            for h in range(hits):
                j = i + h * beat // hits
                out[j:j + hat_n * 2] += (.1 + .4 * where) * noise[:hat_n * 2] * _env(hat_n * 2, .03)
            m = beat
            out[i:i + m] += .02 * (1 + 7 * where) * bright[np.arange(m) % SR]
    return out[:n]


def song(bpm: float = 128, seed: int = 0, root: float = 55.0, plan=None) -> np.ndarray:
    plan = plan or [("intro", 4), ("groove", 8), ("breakdown", 4), ("build", 4), ("drop", 8), ("groove", 4)]
    x = np.concatenate([section(k, bpm, b, root, seed + i) for i, (k, b) in enumerate(plan)])
    return (x / max(1e-6, np.abs(x).max()) * .8).astype(np.float32)
