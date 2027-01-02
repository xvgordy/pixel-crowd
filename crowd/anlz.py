"""rekordbox's own analysis of a song: its waveform in detail, its beats and its parts. Files are only read."""

from __future__ import annotations

import struct
from pathlib import Path

import numpy as np

RATE = 150  # columns a second in the detailed waveform
KEEP = 2  # columns put together into one
TOP = 31  # steps from silent to loudest
PARTS = {1: {1: "Intro", 2: "Up", 3: "Down", 5: "Chorus", 6: "Outro"}, 2: {1: "Intro", 8: "Bridge", 9: "Chorus", 10: "Outro"}, 3: {1: "Intro", 8: "Bridge", 9: "Chorus", 10: "Outro"}}


def tags(raw: bytes) -> dict[str, bytes]:
    if raw[:4] != b"PMAI":
        return {}
    out, at = {}, struct.unpack(">I", raw[4:8])[0]
    while at + 12 <= len(raw):
        name, head, size = raw[at:at + 4], *struct.unpack(">II", raw[at + 4:at + 12])
        if size < 12 or at + size > len(raw):
            break
        out.setdefault(name.decode("ascii", "replace"), raw[at:at + size])
        at += size
    return out


def bands(t: dict[str, bytes]) -> np.ndarray | None:
    """Loudness of low, middle and high for every column, from the best kind of waveform there is."""
    if "PWV7" in t:
        n = struct.unpack(">I", t["PWV7"][16:20])[0]
        b = np.frombuffer(t["PWV7"][24:24 + n * 3], np.uint8)
        b = b[:len(b) // 3 * 3].reshape(-1, 3).astype(np.float32)
        return b[:, [2, 0, 1]]  # stored as middle, high, low
    if "PWV5" in t:
        n = struct.unpack(">I", t["PWV5"][16:20])[0]
        v = np.frombuffer(t["PWV5"][24:24 + n * 2], ">u2").astype(np.int32)
        h = ((v >> 2) & 31).astype(np.float32)
        rgb = np.stack([(v >> 13) & 7, (v >> 10) & 7, (v >> 7) & 7], 1).astype(np.float32)
        return h[:, None] * rgb / np.maximum(rgb.max(1, keepdims=True), 1)
    if "PWV3" in t:
        n = struct.unpack(">I", t["PWV3"][16:20])[0]
        b = np.frombuffer(t["PWV3"][24:24 + n], np.uint8)
        h, w = (b & 31).astype(np.float32), (b >> 5) / 7
        return np.stack([h, h * (.4 + .4 * w), h * w * .7], 1)
    return None


def beats(t: dict[str, bytes]) -> tuple[list[int], list[int]]:
    raw = t.get("PQTZ")
    if not raw:
        return [], []
    n = min(struct.unpack(">I", raw[20:24])[0], (len(raw) - 24) // 8)
    a = np.frombuffer(raw[24:24 + n * 8], np.dtype([("beat", ">u2"), ("bpm", ">u2"), ("ms", ">u4")]))
    return a["ms"].astype(int).tolist(), a["ms"][a["beat"] == 1].astype(int).tolist()


def parts(raw: bytes, ms: list[int]) -> list[list]:
    try:
        from pyrekordbox.anlz import AnlzFile
        head = bytearray(raw[:struct.unpack(">I", raw[4:8])[0]])
        piece = tags(raw)["PSSI"]
        head[8:12] = struct.pack(">I", len(head) + len(piece))
        c = AnlzFile.parse(bytes(head) + piece).get_tag("PSSI").content
        out = []
        for e in c.entries:
            if not 1 <= e.beat <= len(ms):
                continue
            k = int(e.kind)
            name = PARTS.get(int(c.mood), {}).get(k) or ("Verse" if int(c.mood) in (2, 3) else "")
            if name and (not out or out[-1][1] != name):
                out.append([round(ms[e.beat - 1] / 1000, 2), name])
        return out
    except Exception:
        return []


def detail(dat: Path) -> dict | None:
    t: dict[str, bytes] = {}
    ext = b""
    for f in (dat, dat.with_suffix(".EXT"), dat.with_suffix(".2EX")):
        if f.is_file() and f.stat().st_size < 20_000_000:
            raw = f.read_bytes()
            got = tags(raw)
            if "PSSI" in got:
                ext = raw
            t.update({k: v for k, v in got.items() if k not in t})
    b = bands(t)
    if b is None or len(b) < RATE:
        return None
    b = b[:len(b) // KEEP * KEEP].reshape(-1, KEEP, 3).max(1)
    top = max(1.0, float(np.percentile(b.max(1), 99.5)))
    q = np.clip(np.round(b / top * TOP), 0, TOP).astype(np.uint8) + 48  # "0" to "O"
    ms, ones = beats(t)
    return {"rate": RATE / KEEP, "top": TOP, "low": q[:, 0].tobytes().decode(), "mid": q[:, 1].tobytes().decode(), "high": q[:, 2].tobytes().decode(), "beats": ms, "ones": ones, "parts": parts(ext, ms) if ext else []}
