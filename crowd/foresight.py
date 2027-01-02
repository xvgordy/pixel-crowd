"""What the crowd makes of a song before it plays, and what they text each other on the way home. NVIDIA writes it; everything is checked here."""

from __future__ import annotations

import json
import os
import random
import re
import threading
import time
from pathlib import Path

from .brain import BAD, BrainProblem, first_json
from .lasers import COLOURS, FIGS
from .memory import Memory
from .music import GENRES
from .music import genre as as_genre
from .people import PEOPLE

MOVES = ("jump", "sway", "two-step", "headbang", "shuffle", "arms-up", "bounce")
KEEP, GAP, RETRY = 1000, 8.0, 600.0
MANNERS = "Nobody asks for songs or changes, mentions musical keys, or names a real artist. No swearing, no drugs, nothing sexual, no emoji."


def _yes(v) -> bool:
    return v is True or str(v).strip().lower() in ("true", "yes")


def _few(v, allowed, most: int) -> list[str]:
    return list(dict.fromkeys(x for x in v if isinstance(x, str) and x in allowed))[:most] if isinstance(v, list) else []


def _said(x, ids: set[str], longest: int) -> dict | None:
    if not isinstance(x, dict) or not isinstance(x.get("text"), str):
        return None
    who, text = str(x.get("who", "")), " ".join(x["text"].split()).strip("\"' ")
    return {"who": who, "text": text} if who in ids and 2 <= len(text) <= longest and not BAD.search(text) and text.isprintable() else None


def clean(got: dict, ids: set[str]) -> dict:
    sign = " ".join(got["sign"].upper().replace("'", "").split()) if isinstance(got.get("sign"), str) else ""
    if not re.fullmatch(r"[A-Z0-9 !?]{2,12}", sign) or BAD.search(sign):
        sign = ""
    raw = got.get("lines") if isinstance(got.get("lines"), dict) else {}
    lines = {}
    for moment in ("build", "drop", "love"):
        out: dict[str, dict] = {}
        for x in raw[moment] if isinstance(raw.get(moment), list) else []:
            if (s := _said(x, ids, 44)) and len(out) < 3:
                out.setdefault(s["who"], s)
        lines[moment] = list(out.values())
    light = got.get("lasers") if isinstance(got.get("lasers"), dict) else {}
    g, move = got.get("genre"), got.get("move")
    return {"genre": (as_genre(g) or "") if isinstance(g, str) else "", "move": move if isinstance(move, str) and move in MOVES else "", "sing": _yes(got.get("sing")), "pit": _yes(got.get("pit")), "sign": sign, "lines": lines, "lasers": {"figs": _few(light.get("figs"), FIGS, 3), "colours": _few(light.get("colours"), COLOURS, 3)}}


def prompt(song: dict, facts: dict, people: list[dict]) -> str:
    known = {"title": str(song.get("title", ""))[:120], "artist": str(song.get("artist", ""))[:120], **{k: v for k, v in facts.items() if v not in (None, "", 0, [])}}
    return ("A DJ is about to play this song to a party crowd. How will they take it? Go by what you know of the song and by these facts:\n" + json.dumps(known, ensure_ascii=False) + "\n"
            'Answer with ONE JSON object and nothing else: {"genre": one of [' + ", ".join(GENRES) + '], "move": one of [' + ", ".join(MOVES) + "], "
            '"sing": true only if crowds really sing along to it, "pit": true only if people mosh to it, "sign": "what someone holds up, 12 characters at most, capitals", '
            '"lines": {"build": [{"who": id, "text": "shouted while it builds"}], "drop": [...], "love": [...]}, "lasers": {"figs": [two of ' + ", ".join(FIGS[1:]) + '], "colours": [two or three of ' + ", ".join(COLOURS) + ' that suit its title and mood]}}\n'
            "Two or three lines each for build, drop and love, under 40 characters, funny, natural, about this very song. " + MANNERS + "\nThe people:\n" + "\n".join(f"- {p['id']}: {p['about']}" for p in people))


def group_chat(ask, recap: dict, people: list[dict]) -> list[dict]:
    songs = [{"title": str(s.get("title", ""))[:80], "minutes": round((s.get("secs") or 0) / 60, 1), "mood": s.get("avg"), "change": s.get("moved")} for s in recap.get("songs") or []]
    if len(songs) > 30:  # the ones they would talk about
        songs = sorted(songs, key=lambda s: -abs(s["change"] or 0))[:30]
    some = random.sample(people, min(6, len(people)))
    got = first_json(ask("These people were at a party and text each other on the way home. Mood runs from 0 to 100. This is all that happened:\n" + json.dumps({**{k: recap.get(k) for k in ("venue", "minutes", "average", "peak")}, "songs": songs}, ensure_ascii=False) + "\n"
                         "Write their group chat: 6 to 9 messages, each under 80 characters, funny and natural, answering each other. Talk about the best and the worst moment, and make up no events, songs or numbers. " + MANNERS + "\nThe people:\n" + "\n".join(f"- {p['id']}: {p['name']}. {p['about']}" for p in some) + "\n"
                         'Answer with ONE JSON object: {"messages": [{"who": id, "text": "..."}]}', 700, .7))
    names = {p["id"]: p["name"] for p in some}
    raw = got.get("messages")
    out = [{"who": s["who"], "name": names[s["who"]], "text": s["text"]} for x in (raw if isinstance(raw, list) else []) if (s := _said(x, set(names), 90))][:9]
    if len(out) < 3:
        raise BrainProblem("They had nothing to say this time. Try again.", True)
    return out


class Foresight:
    def __init__(self, path: Path | None, ask):
        self.path, self.ask = path, ask
        self._lock = threading.Lock()
        self._kept: dict[str, dict] = {}
        self._queue: dict[str, tuple[dict, dict]] = {}
        self._failed: dict[str, float] = {}
        self._last = -GAP
        try:
            got = json.loads(path.read_text()) if path and path.is_file() else {}
            ids = {p["id"] for p in PEOPLE}
            self._kept = {str(k): clean(v, ids) for k, v in got.items() if isinstance(v, dict)}
        except (ValueError, AttributeError, OSError):
            pass  # a broken file is built again, song by song

    def of(self, song: dict) -> dict:
        with self._lock:
            return self._kept.get(Memory.key(song), {})

    def want(self, song: dict, facts: dict, now: float | None = None) -> None:
        k, now = Memory.key(song), time.monotonic() if now is None else now
        with self._lock:
            if not song.get("title") or k in self._kept or k in self._queue or now - self._failed.get(k, -RETRY) < RETRY:
                return
            self._queue[k] = (dict(song), dict(facts))
            while len(self._queue) > 12:  # scrolling through a playlist must not pile up
                self._queue.pop(next(iter(self._queue)))

    def work(self, now: float) -> bool:
        with self._lock:
            if now - self._last < GAP or not self._queue:
                return False
            k, (song, facts) = self._queue.popitem()
            self._last = now
        people = random.sample(PEOPLE, 4)
        try:
            got = clean(first_json(self.ask(prompt(song, facts, people), 600, .6)), {p["id"] for p in people})
        except Exception:
            with self._lock:
                self._failed[k] = now
            return True
        with self._lock:
            self._kept[k] = got
            while len(self._kept) > KEEP:
                self._kept.pop(next(iter(self._kept)))
            text = json.dumps(self._kept, ensure_ascii=False)
        self._save(text)
        return True

    def again(self) -> None:
        """A new key: songs that failed may be asked about at once."""
        with self._lock:
            self._failed.clear()

    def _save(self, text: str) -> None:
        if not self.path:
            return
        try:
            new = self.path.with_suffix(".new")
            new.write_text(text)
            os.chmod(new, 0o600)
            os.replace(new, self.path)
        except OSError:
            pass
