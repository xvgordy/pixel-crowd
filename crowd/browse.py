"""The list that is open in rekordbox: SoundCloud, a playlist, downloads, anything.

rekordbox tells other programs where its rows are but not what they say. So the words are read off a picture of its window,
with the text recognition built into macOS. The picture stays in memory and is thrown away.
"""

from __future__ import annotations

import re
import threading
import time
from collections import Counter

import numpy as np

from .screen import Node, Rekordbox, ScreenProblem

COLUMNS = {"track title": "title", "title": "title", "artist": "artist", "key": "key", "bpm": "bpm", "genre": "genre", "time": "time", "#": "no"}
KEY = re.compile(r"^(1[0-2]|[1-9])\s*([ABab])$")


def shape(nodes: list[Node]) -> dict | None:
    cols = {}
    for n in nodes:
        name = COLUMNS.get(str(n.title or n.value or "").strip().lower())
        if n.role == "AXGroup" and name and 10 <= n.h <= 40 and n.w >= 14:
            cols.setdefault(name, n)
    if "title" not in cols:
        return None
    head = cols["title"]
    body = [n for n in nodes if n.role == "AXGroup" and n.w > 300 and n.h >= 10 and n.x <= head.x and n.x + n.w >= head.x + head.w * .5]
    below = [n for n in body if n.y >= head.y + head.h - 1 - n.h]
    # rows are the parts that repeat: same left edge, same width, same height
    kinds = Counter((round(n.x), round(n.w), round(n.h)) for n in below if 12 <= n.h <= 60 and n.y >= head.y + head.h - n.h * .99)
    if not kinds:
        return None
    (left, wide, row), _ = max(kinds.items(), key=lambda k: (k[1], k[0][1]))
    rows = [n for n in below if (round(n.x), round(n.w), round(n.h)) == (left, wide, row) and n.y > head.y + 1]
    whole = [n for n in body if round(n.x) == left and round(n.w) == wide and round(n.h) % row == 0 and (n.h > row or n in rows) and any(abs((r.y - n.y) % row) < 1 or abs((r.y - n.y) % row - row) < 1 for r in rows)]
    if not whole:
        return None
    all_ = max(whole, key=lambda n: n.h)
    views = [n for n in body if abs(n.y - (head.y + head.h)) < 2 and round(n.x) == left and n.h < 5000 and n.w < all_.w and n is not all_]
    view = min(views, key=lambda n: n.h * n.w) if views else None
    top = head.y + head.h
    bottom = view.y + view.h if view else max(n.y + n.h for n in rows)
    right = view.x + view.w if view else all_.x + all_.w
    return {"list": all_.ref, "tall": all_.h, "wide": all_.w, "row": row, "y0": all_.y, "count": round(all_.h / row), "top": top, "bottom": bottom, "left": left, "right": right, "head": (left, head.y - 27, 330.0, 26.0),
            "cols": {k: (n.x, min(n.w, right - n.x)) for k, n in cols.items() if n.x < right - 12}}


def visible(s: dict) -> list[int]:
    out, i = [], max(0, int((s["top"] - s["y0"]) / s["row"]))
    while i < s["count"]:
        y = s["y0"] + i * s["row"]
        if y + s["row"] * .8 > s["bottom"]:
            break
        if y >= s["top"] - s["row"] * .2:
            out.append(i)
        i += 1
    return out


def tidy_key(t: str) -> str:
    t = t.strip().upper().replace(" ", "")
    if KEY.match(t):
        return t
    if re.fullmatch(r"(1[0-2]|[1-9])[8]", t):  # an 8 where a B stands
        return t[:-1] + "B"
    if re.fullmatch(r"(1[0-2]|[1-9])4", t):
        return t[:-1] + "A"
    return ""


def tidy_bpm(t: str) -> float:
    m = re.search(r"\d{2,3}(?:[.,]\d{1,2})?", t.replace("O", "0").replace("o", "0"))
    v = float(m[0].replace(",", ".")) if m else 0.0
    if v > 260 and v < 26000:  # the point was not seen
        v = v / 100 if v >= 4000 else v / 10
    return v if 40 <= v <= 260 else 0.0


def heading(t: str) -> tuple[str, int]:
    m = re.search(r"^(.*?)\s*[(\[{]\s*([\d.,]+)\s*[Tt]rac", t)
    if m:
        return m[1].strip(), int(re.sub(r"\D", "", m[2]) or 0)
    return t.strip(), 0


def glow(img: np.ndarray, k: float, n) -> float:
    """How much of a button is in colour. rekordbox lights a button by colouring it, and says nothing about it in words."""
    a = img[int(max(0, n.y + 1) * k):int((n.y + n.h - 1) * k), int(max(0, n.x + 1) * k):int((n.x + n.w - 1) * k), :3].astype(float)
    if not a.size:
        return 0.0
    hi, lo = a.max(2), a.min(2)
    return float(np.mean((hi > 90) & (hi - lo > .4 * hi)))


def lamps(img: np.ndarray, k: float, found: dict | None) -> dict:
    out: dict = {"decks": {}, "fx": []}
    for d in (found or {}).get("decks", []):
        g = {n: glow(img, k, x) for n, x in (d.get("gear") or {}).items() if x is not None}
        out["decks"][d["no"]] = {"looping": g.get("loop", 0) > .3, "quantize": g.get("quantize", 0) > .3 if "quantize" in g else None, "lock": g.get("lock", 0) > .3 if "lock" in g else None, "master": g.get("master", 0) > .1 if "master" in g else None,
                                 "off": [t for t in ("vocal", "inst", "drums") if t in g and not .03 < g[t] < .6]}
    for f in (found or {}).get("fx", []):
        out["fx"].append({"on": glow(img, k, f["name"]) > .3, "to": [t for t, n in f["to"].items() if n is not None and glow(img, k, n) > .3]})
    return out


def picked(img: np.ndarray, scale: float, s: dict, rows: list[int]) -> int | None:
    best, best_v = None, 22.0
    x0, x1 = int(s["left"] * scale), int(min(s["right"], s["left"] + 900) * scale)
    for i in rows:
        y = int((s["y0"] + (i + .12) * s["row"]) * scale)
        line = img[max(0, y):y + max(1, int(scale)), x0:x1, :3].astype(float).reshape(-1, 3)
        if len(line):
            r, _, b = np.median(line, 0)
            if b - r > best_v:
                best, best_v = i, b - r
    return best


def may_look() -> bool:
    import Quartz as Q
    return bool(Q.CGPreflightScreenCaptureAccess())


def ask_to_look() -> None:
    import Quartz as Q
    Q.CGRequestScreenCaptureAccess()


def picture(pid: int, size: tuple[float, float], part: tuple[float, float, float, float] | None = None, plain: bool = False) -> tuple[np.ndarray, float]:
    """rekordbox's window as red, green, blue, and how many dots go in one point. With `part` only that piece is taken and the rest stays black, which is much quicker. `plain` takes one dot per point."""
    import Quartz as Q
    wins = [w for w in Q.CGWindowListCopyWindowInfo(Q.kCGWindowListOptionAll | Q.kCGWindowListExcludeDesktopElements, Q.kCGNullWindowID) or [] if w.get("kCGWindowOwnerPID") == pid and w.get("kCGWindowLayer") == 0]
    fits = [w for w in wins if abs(w["kCGWindowBounds"]["Width"] - size[0]) < 3 and abs(w["kCGWindowBounds"]["Height"] - size[1]) < 3]
    if not fits:
        raise ScreenProblem("rekordbox's window is not showing.")
    at = fits[0]["kCGWindowBounds"]
    area = Q.CGRectNull if part is None else Q.CGRectMake(at["X"] + part[0], at["Y"] + part[1], part[2], part[3])
    im = Q.CGWindowListCreateImage(area, Q.kCGWindowListOptionIncludingWindow, fits[0]["kCGWindowNumber"], Q.kCGWindowImageBoundsIgnoreFraming | (Q.kCGWindowImageNominalResolution if plain else Q.kCGWindowImageBestResolution))
    if im is None:
        raise ScreenProblem("macOS did not hand over a picture of rekordbox.")
    w, h, line = Q.CGImageGetWidth(im), Q.CGImageGetHeight(im), Q.CGImageGetBytesPerRow(im)
    raw = np.frombuffer(bytes(Q.CGDataProviderCopyData(Q.CGImageGetDataProvider(im))), np.uint8)
    img = raw[:h * line].reshape(h, line)[:, :w * 4].reshape(h, w, 4)[:, :, 2::-1]
    if part is None:
        return img, w / size[0]
    k = w / part[2]
    whole = np.zeros((int(size[1] * k) + 2, int(size[0] * k) + 2, 3), np.uint8)
    y, x = int(part[1] * k), int(part[0] * k)
    piece = img[:whole.shape[0] - y, :whole.shape[1] - x]
    whole[y:y + piece.shape[0], x:x + piece.shape[1]] = piece
    return whole, k


_vision = None


def bigger(img: np.ndarray, k: int = 2) -> np.ndarray:
    return np.repeat(np.repeat(img, k, 0), k, 1)


def words(img: np.ndarray) -> list[tuple[str, float, float, float, float]]:
    global _vision
    import objc
    import Quartz as Q
    if _vision is None:
        g: dict = {}
        objc.loadBundle("Vision", g, "/System/Library/Frameworks/Vision.framework")
        objc.registerMetaDataForSelector(b"VNImageRequestHandler", b"performRequests:error:", {"arguments": {3: {"type_modifier": b"o"}}})
        _vision = g
    h, w = img.shape[:2]
    rgba = np.dstack([img, np.full((h, w), 255, np.uint8)]).astype(np.uint8).tobytes()
    data = Q.CGDataProviderCreateWithCFData(rgba)
    cg = Q.CGImageCreate(w, h, 8, 32, w * 4, Q.CGColorSpaceCreateDeviceRGB(), Q.kCGImageAlphaNoneSkipLast, data, None, False, Q.kCGRenderingIntentDefault)
    req = _vision["VNRecognizeTextRequest"].alloc().init()
    req.setRecognitionLevel_(0)  # the careful one
    req.setUsesLanguageCorrection_(False)
    ok = _vision["VNImageRequestHandler"].alloc().initWithCGImage_options_(cg, {}).performRequests_error_([req], None)
    if not (ok[0] if isinstance(ok, tuple) else ok):
        return []
    out = []
    for o in req.results() or []:
        top = o.topCandidates_(1)
        if top and len(top):
            b = o.boundingBox()
            out.append((str(top[0].string()), b.origin.x * w, (1 - b.origin.y - b.size.height) * h, b.size.width * w, b.size.height * h))
    return out


GAP = 44  # empty dots put between two columns, so that their words are not run together


def sheet(img: np.ndarray, scale: float, s: dict, rows: list[int], names: list[str]) -> tuple[np.ndarray, list[tuple[str, int, int]]]:
    y0, y1 = int((s["y0"] + rows[0] * s["row"]) * scale), int((s["y0"] + (rows[-1] + 1) * s["row"]) * scale)
    parts, where, x = [], [], GAP
    ground = np.zeros((y1 - y0, GAP, 3), np.uint8) + 16
    parts.append(ground)
    for n in names:
        a, w = s["cols"][n]
        cut = img[y0:y1, int((a + 2) * scale):int((a + w - 1) * scale)]
        parts += [cut, ground]
        where.append((n, x, x + cut.shape[1]))
        x += cut.shape[1] + GAP
    return np.concatenate(parts, 1), where


def fill(found: list[tuple], where: list[tuple[str, int, int]], tall: float, rows: list[int]) -> dict[int, dict]:
    out: dict[int, dict] = {}
    for text, x, y, w, h in sorted(found, key=lambda f: f[1]):
        k = int((y + h / 2) / tall)
        name = next((n for n, a, b in where if a - 6 <= x + w / 2 <= b + 6), None)
        if name is None or not 0 <= k < len(rows) or h > tall * 1.6:
            continue
        r = out.setdefault(rows[k], {})
        r[name] = (r.get(name, "") + " " + text).strip()
    return out


class Browser:
    """Keeps up with the open list. Rows that were in view once are remembered while the list stays the same."""

    def __init__(self, rb: Rekordbox, library=None, look=picture, read=words):
        self.rb, self.library, self._look, self._read = rb, library, look, read
        self.name, self.count, self.rows, self.view, self.pick = "", 0, {}, [], None
        self.shape: dict | None = None
        self.problem = "Not looked yet."
        self._last = None
        self.lights, self.lit_at = {"decks": {}, "fx": []}, 0.0
        self._prints: dict[int, int] = {}  # what each row looked like when it was read
        self._full, self._job, self.waiting = -9.0, None, threading.Event()

    def _where(self) -> dict | None:
        """The list's shape. Looking through the whole window takes long, so in between only the list itself is asked where it has scrolled to."""
        s, now = self.shape, time.monotonic()
        if s and s.get("list") is not None and now - self._full < 2 and hasattr(self.rb, "place"):
            at = self.rb.place(s["list"])
            if at and abs(at[3] - s["tall"]) < 1 and abs(at[2] - s["wide"]) < 1:
                return {**s, "y0": at[1]}
        self._full = now
        return shape(self.rb.scan())

    def step(self, later: bool = False) -> bool:
        """Look once. True when something is different. With `later`, reading the words is left to `words_waiting`, so the highlight never waits for it."""
        self.shape = s = self._where()
        app = self.rb.app()
        if app is None:
            self.problem = "rekordbox is not open."
            return False
        pid, t = app.processIdentifier(), time.monotonic()
        real = self._look is picture  # the real window is taken in two pieces: the list often, the buttons now and then
        if real:
            if t - self.lit_at > .22:
                self.lights, self.lit_at = lamps(*picture(pid, self.rb._size, plain=True), self.rb.found), t
        if s is None:
            self.problem = "The song list is not showing in rekordbox."
            return False
        if real:
            top = max(0.0, s["head"][1] - 2)
            img, k = picture(pid, self.rb._size, (s["left"], top, min(s["right"], self.rb._size[0]) - s["left"], min(s["bottom"] + s["row"] * .3, self.rb._size[1]) - top))
        else:
            img, k = self._look(pid, self.rb._size)
            self.lights, self.lit_at = lamps(img, k, getattr(self.rb, "found", None)), t
        rows = visible(s)
        hx, hy, hw, hh = s["head"]
        head = img[int(max(0, hy) * k):int((hy + hh) * k), int(hx * k):int((hx + hw) * k)]
        now = picked(img, k, s, rows)
        self.problem = ""
        names = [n for n in ("title", "artist", "key", "genre", "bpm", "time") if n in s["cols"]]
        page, where = sheet(img, k, s, rows, names) if rows else (np.zeros((1, 1, 3), np.uint8), [])
        # words are read again only where they changed; the highlight alone does not count
        high = page.shape[0] // len(rows) if rows else 1
        ink = page.max(2) > 120
        prints = {i: hash(ink[n * high:(n + 1) * high].tobytes()) for n, i in enumerate(rows)}
        mark = (tuple(prints.items()), hash((head.max(2) > 120).tobytes()), s["count"], tuple(rows), getattr(self.library, "stamp", 0))
        moved = now != self.pick or rows != self.view
        if mark == self._last:
            self.pick = now
            return moved
        if self._last and (mark[-1] != self._last[-1] or mark[1:3] != self._last[1:3]):
            self.rows, self._prints = {}, {}  # another list, or the library has been read since: start afresh
        named = self._last is not None and mark[1:3] == self._last[1:3] and self.name != ""
        self.view, self.pick, self._last = rows, now, mark
        new = [n for n, i in enumerate(rows) if self._prints.get(i) != prints[i]]  # turning the knob brings one new row, not ten
        part = np.concatenate([page[n * high:(n + 1) * high] for n in new]) if new else page[:0]
        job = (mark, None if named else bigger(np.pad(head, ((14, 14), (14, 40), (0, 0)), constant_values=16)), part, where, high, [rows[n] for n in new], s["count"], prints)
        if later:
            self._job = job
            self.waiting.set()
        else:
            self._take(job)
        return True

    def words_waiting(self) -> bool:
        self.waiting.clear()
        job, self._job = self._job, None
        if job is None:
            return False
        self._take(job)
        return True

    def _take(self, job: tuple) -> None:
        mark, head, page, where, high, rows, count, prints = job
        big = " ".join(t for t, *_ in sorted(self._read(head), key=lambda f: f[1])) if head is not None else None
        got = fill(self._read(page), where, high, rows) if rows else {}
        if self._last and mark[1:3] != self._last[1:3]:
            return  # another list was opened meanwhile
        if big is not None:
            name, n = heading(big)
            self.name, self.count = name, n or count
        if not got and not self.rows:
            self.count = 0
        fresh = dict(self.rows)
        for i, r in got.items():
            if r.get("title"):
                fresh[i] = self._row(i, r)
        self._prints.update({i: prints[i] for i in rows})
        self.rows = fresh

    def _row(self, i: int, r: dict) -> dict:
        title, artist = r["title"].strip(), r.get("artist", "").strip()
        bpm, key = tidy_bpm(r.get("bpm", "")), tidy_key(r.get("key", ""))
        s = self.library.match_cut(title, artist, bpm) if self.library else None
        from .music import genre
        return {"no": i, "title": s["title"] if s else title, "artist": s["artist"] if s else artist, "bpm": bpm or (s or {}).get("bpm", 0), "key": key or (s or {}).get("key", ""),
                "genre": genre(r.get("genre", "")) or (s or {}).get("genre", ""), "tag": r.get("genre", ""), "secs": (s or {}).get("secs", 0), "id": (s or {}).get("id", ""), "shown": title}

    def snapshot(self) -> dict:
        lo, hi = (self.view[0], self.view[-1]) if self.view else (0, -1)
        return {"name": self.name, "count": self.count, "pick": self.pick, "from": lo, "to": hi, "rows": [r for _, r in sorted(self.rows.items())], "problem": self.problem}


__all__ = ["Browser", "may_look", "ask_to_look", "time"]
