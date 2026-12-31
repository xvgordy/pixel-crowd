"""Your rekordbox library, read from a copy so the real one is never touched, and what to play next from it."""

from __future__ import annotations

import base64
import re
import shutil
import tempfile
import threading
import time
import unicodedata
from pathlib import Path

from .music import closeness, genre, key, key_match, tempo_match

HOME = Path.home() / "Library/Pioneer/rekordbox"


class LibraryProblem(Exception):
    pass


def fold(text: str) -> str:
    t = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def read(home: Path = HOME) -> dict:
    if not (home / "master.db").exists():
        raise LibraryProblem("rekordbox has no library on this Mac yet.")
    from pyrekordbox import MasterDatabase
    tmp = Path(tempfile.mkdtemp(prefix="pixelcrowd-"))
    try:
        for n in ("master.db", "master.db-wal", "master.db-shm"):
            if (home / n).exists():
                shutil.copy2(home / n, tmp / n)
        db = MasterDatabase(tmp / "master.db", db_dir=str(home))
        try:
            songs = []
            for r in db.get_content():
                if not r.Title or getattr(r, "rb_local_deleted", 0):
                    continue
                g = r.GenreName or ""
                songs.append({"id": str(r.ID), "title": r.Title.strip(), "artist": (r.ArtistName or r.SrcArtistName or "").strip(), "bpm": round((r.BPM or 0) / 100, 2), "key": r.KeyName or "",
                              "genre": genre(g, r.Title), "tag": g, "secs": int(r.Length or 0), "plays": int(r.DJPlayCount or 0), "stars": int(r.Rating or 0), "added": str(r.StockDate or r.created_at or "")[:10],
                              "from": "soundcloud" if (r.FolderPath or "").startswith("soundcloud") else "stream" if re.match(r"[a-z]+:", r.FolderPath or "") else "file",
                              "art": r.ImagePath or "", "wave": r.AnalysisDataPath or ""})
            cues: dict[str, list] = {}
            try:  # the hot cues and memory cues you set
                for q in db.get_cue():
                    k = int(q.Kind or 0)
                    if not getattr(q, "rb_local_deleted", 0) and (q.InMsec or 0) >= 0:
                        cues.setdefault(str(q.ContentID), []).append([round((q.InMsec or 0) / 1000, 3), "ABC DEFGH"[k - 1].strip() if 1 <= k <= 9 else ""])
            except Exception:
                cues = {}
            for s in songs:
                s["cues"] = sorted(cues.get(s["id"], []))[:24]
            known = {s["id"] for s in songs}
            lists = [{"id": str(p.ID), "name": p.Name, "songs": ids} for p in db.get_playlist() if p.Attribute == 0
                     and (ids := [str(x.ContentID) for x in sorted(p.Songs, key=lambda x: x.TrackNo or 0) if str(x.ContentID) in known])]
            nights = [{"name": h.Name.replace("HISTORY ", ""), "songs": ids} for h in list(db.get_history())[-60:]
                      if (ids := [str(x.ContentID) for x in sorted(h.Songs, key=lambda x: x.TrackNo or 0) if str(x.ContentID) in known])]
        finally:
            db.close()
    except LibraryProblem:
        raise
    except Exception as exc:
        raise LibraryProblem("The rekordbox library could not be read. It may be from a newer version.") from exc
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"songs": songs, "lists": lists, "nights": nights}


class Library:
    def __init__(self, reader=read, home: Path = HOME):
        self._read, self.home = reader, home
        self._lock = threading.Lock()
        self.songs: list[dict] = []
        self.by_id: dict[str, dict] = {}
        self.lists: list[dict] = []
        self.nights: list[dict] = []
        self.problem = ""
        self.loaded_at = 0.0
        self._folds: dict[str, str] = {}
        self._after: dict[str, dict[str, int]] = {}
        self._stamp = None
        self.stamp = 0  # goes up each time the library is read

    def _mark(self):
        return tuple((self.home / n).stat().st_mtime_ns if (self.home / n).exists() else 0 for n in ("master.db", "master.db-wal"))

    def load(self, force: bool = False) -> bool:
        with self._lock:
            stamp = self._mark()
            if not force and self.songs and stamp == self._stamp:
                return False
            try:
                got = self._read()
            except LibraryProblem as exc:
                self.problem = str(exc)
                return False
            self.songs, self.lists, self.nights = got["songs"], got["lists"], got["nights"]
            self._folds_title = {}
            self.by_id = {s["id"]: s for s in self.songs}
            self._folds = {s["id"]: f"{fold(s['title'])} {fold(s['artist'])} {fold(s['tag'])} {s['genre']} {s['key'].lower()}" for s in self.songs}
            self._after = {}
            for n in self.nights:
                for a, b in zip(n["songs"], n["songs"][1:]):
                    if a != b:
                        d = self._after.setdefault(a, {})
                        d[b] = d.get(b, 0) + 1
            self.problem, self.loaded_at, self._stamp = "", time.time(), stamp
            self.stamp += 1
            return True

    def search(self, text: str = "", playlist: str = "", sort: str = "", limit: int = 60) -> list[dict]:
        pool = self.songs
        if playlist:
            ids = next((p["songs"] for p in self.lists if p["id"] == playlist), [])
            pool = [self.by_id[i] for i in ids]
        want = fold(text).split()
        nums = re.search(r"\b(\d{2,3})\s*(?:-|to)\s*(\d{2,3})\b", text or "")
        if nums:  # "124-128" means a tempo
            lo, hi = sorted((int(nums[1]), int(nums[2])))
            want = [w for w in want if w not in (nums[1], nums[2], "to", "bpm")]
            pool = [s for s in pool if lo <= s["bpm"] <= hi + .99]
        if want:
            hits = []
            for s in pool:
                f = self._folds[s["id"]]
                if all(w in f for w in want):
                    t = fold(s["title"])
                    hits.append((0 if t == " ".join(want) else 1 if t.startswith(want[0]) else 2, -s["plays"], s))
            pool = [h[2] for h in sorted(hits, key=lambda h: h[:2])]
        by = {"bpm": lambda s: s["bpm"], "title": lambda s: fold(s["title"]), "new": lambda s: s["added"], "plays": lambda s: s["plays"]}.get(sort)
        if by:
            pool = sorted(pool, key=by, reverse=sort in ("new", "plays"))
        return pool[:limit]

    def match(self, title: str, artist: str = "", bpm: float = 0) -> dict | None:
        t, a = fold(title), fold(artist)
        if not t:
            return None
        hits = [s for s in self.songs if fold(s["title"]) == t] or ([s for s in self.songs if len(t) > 11 and fold(s["title"]).startswith(t)])
        if len(hits) > 1 and a:
            hits = [s for s in hits if fold(s["artist"]) == a or (len(a) > 5 and fold(s["artist"]).startswith(a))] or hits
        if len(hits) > 1 and bpm:
            hits = sorted(hits, key=lambda s: abs(s["bpm"] - bpm))
        return hits[0] if hits else None

    def match_cut(self, title: str, artist: str = "", bpm: float = 0) -> dict | None:
        """The song behind a row whose words were read off a picture: they may be cut short, with a letter or two misread."""
        from difflib import SequenceMatcher
        t, a = fold(title), fold(artist)
        if len(t) < 3:
            return None
        best, best_v = None, .86
        for s in self.songs:
            f = self._folds_title.get(s["id"])
            if f is None:
                f = self._folds_title[s["id"]] = (fold(s["title"]), fold(s["artist"]))
            if f[0][:2] != t[:2] and f[0][1:4] != t[1:4]:
                continue
            v = 1.0 if f[0] == t else SequenceMatcher(None, f[0][:len(t)], t, autojunk=False).ratio() * (.98 if len(f[0]) >= len(t) else .8)
            if v < .86:
                continue
            if a:
                w = SequenceMatcher(None, f[1][:len(a)], a, autojunk=False).ratio()
                if w < .6:
                    continue
                v = v * .75 + w * .25
            if bpm and s["bpm"]:
                v -= min(.1, abs(s["bpm"] - bpm) * .02)
            if v > best_v:
                best, best_v = s, v
        return best

    _folds_title: dict = {}

    def words_to_find(self, song: dict) -> tuple[str, int]:
        """What to type into rekordbox so that this song comes up, and how many songs will come up with it."""
        def count(q: str) -> int:
            ws = [w for w in q.lower().split() if w]
            return sum(1 for s in self.songs if all(w in f"{s['title']} {s['artist']} {s['tag']}".lower() for w in ws))
        title = " ".join(song["title"].split())
        best = (title, count(title))
        for q in (title, f"{title} {song['artist']}"):
            n = count(q)
            if n and n < best[1]:
                best = (q, n)
            if n == 1:
                return q, 1
        return best

    def next_songs(self, now: dict | None, taste: dict[str, float] | None = None, played: list[str] = (), want: str = "", lift: float = 0.0, limit: int = 8, pool: list[dict] | None = None) -> list[dict]:
        """Songs that mix well out of `now` and suit the people here. Every reason given is one that counted."""
        out, done, before = [], set(played), self._after.get(now["id"], {}) if now else {}
        for s in pool if pool is not None else self.songs:
            if s["id"] in done or (now and s["id"] == now["id"]) or not s["bpm"]:
                continue
            why, score = [], 0.0
            if now:
                t, off = tempo_match(now["bpm"], s["bpm"])
                if t < .3:
                    if closeness(s["genre"], want) < 1 if want and s["genre"] else True:
                        continue
                    why.append("a big jump in speed")
                k, how = key_match(now["key"], s["key"])
                score += 34 * t + 8 * k
                if how and k > .7:
                    why.append(how)
                if t >= .3 and abs(off) <= 2:
                    why.append("same speed" if abs(off) < .3 else f"{abs(off):g}% {'slower' if off > 0 else 'faster'}")
                if lift:
                    score += 8 * max(-1.0, min(1.0, lift * (s["bpm"] - now["bpm"]) / 4))
                if s["id"] in before:
                    score += 9
                    why.append("you have mixed these before")
            g = s["genre"]
            if want:
                c = closeness(g, want) if g else .2
                score += 70 * c
                if c == 1:
                    why.insert(0, "what they asked for")
            if taste and g:
                like = taste.get(g, 0.0)
                score += 16 * like
                if like > .45:
                    why.append("this crowd likes " + g)
            score += min(4.0, s["plays"] * .5) + s["stars"] * .8
            out.append((score, {**s, "score": round(score), "why": why[:3]}))
        out.sort(key=lambda x: -x[0])
        got, artists = [], {}
        for _, s in out:  # not five songs by the same artist
            a = fold(s["artist"])
            if a and artists.get(a, 0) >= 2:
                continue
            artists[a] = artists.get(a, 0) + 1
            got.append(s)
            if len(got) >= limit:
                break
        return got

    def _share(self, rel: str) -> Path | None:
        root = (self.home / "share").resolve()
        p = (root / rel.lstrip("/")).resolve()
        return p if rel and p.is_relative_to(root) and p.is_file() else None

    def art(self, song_id: str) -> str:
        s = self.by_id.get(str(song_id))
        p = self._share(s["art"]) if s else None
        if not p or p.stat().st_size > 3_000_000:
            return ""
        kind = "png" if p.suffix.lower() == ".png" else "jpeg"
        return f"data:image/{kind};base64," + base64.b64encode(p.read_bytes()).decode()

    def detail(self, song_id: str) -> dict:
        """The big moving waveform: three bands in small steps, the beats, and the parts of the song."""
        s = self.by_id.get(str(song_id))
        p = self._share(s["wave"]) if s else None
        if not p:
            return _none()
        key = str(p)
        if key not in self._details:
            from .anlz import detail
            if len(self._details) > 24:
                self._details.clear()
            try:
                self._details[key] = detail(p) or _none()
            except Exception:
                return _none()
        return self._details[key]

    _details: dict = {}

    def wave(self, song_id: str, points: int = 240) -> dict:
        """The song's shape as heights from 0 to 1, with how bassy each point is, and where its cues are."""
        s = self.by_id.get(str(song_id))
        p = self._share(s["wave"]) if s else None
        if not p:
            return {"h": [], "c": [], "cues": []}
        try:
            from pyrekordbox.anlz import AnlzFile
            import numpy as np
            h = c = None
            ext = p.with_suffix(".EXT")
            for f, tag in ((ext, "PWV4"), (p, "PWAV")):
                if h is None and f.exists():
                    a = AnlzFile.parse_file(f)
                    if tag in a:
                        h, c = _shape(tag, a.get_tag(tag))
            if h is None:
                return {"h": [], "c": [], "cues": []}
            edges = np.linspace(0, len(h), points + 1).astype(int)
            hs = [float(h[x:max(x + 1, y)].max()) for x, y in zip(edges, edges[1:])]
            cs = [float(c[x:max(x + 1, y)].mean()) for x, y in zip(edges, edges[1:])]
            top = max(max(hs), 1e-6)
            return {"h": [round(v / top, 2) for v in hs], "c": [round(v, 2) for v in cs], "cues": []}
        except Exception:
            return {"h": [], "c": [], "cues": []}


def _none():
    return {"rate": 0, "low": "", "mid": "", "high": "", "beats": [], "ones": [], "parts": []}


def _shape(tag: str, t):
    import numpy as np
    raw = bytes(t.content.entries) if not isinstance(t.content.entries, (bytes, bytearray)) else t.content.entries
    b = np.frombuffer(raw, np.uint8)
    if tag == "PWV4":  # six bytes a column: two of brightness, then loudness of all, low, middle and high
        b = b[:len(b) // 6 * 6].reshape(-1, 6).astype(float)
        low, mid, high = b[:, 3], b[:, 4], b[:, 5]
        total = np.maximum(np.maximum(low, mid), high)
        return total, low / np.maximum(low + mid + high, 1)
    h = (b & 0x1F).astype(float)
    return h, np.full(len(h), .5)


def songs_key(s: dict):
    return key(s["key"])
