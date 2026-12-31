"""What the crowd remembers from other nights: which songs went off, and which emptied the floor. One small file on this Mac."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

KEEP = 1500


def called(title: str) -> str:
    t = re.sub(r"\s*[(\[].*", "", str(title or "")).strip()
    if " - " in t:
        t = t.split(" - ", 1)[1].strip()
    t = re.sub(r"\s+(feat|ft)\.?\s.*", "", t, flags=re.I)
    return t if 2 <= len(t) <= 30 else ""


class Memory:
    def __init__(self, path: Path | None = None):
        self.path = path
        self.songs: dict[str, dict] = {}
        if path and path.is_file():
            try:
                got = json.loads(path.read_text())
                self.songs = {str(k): {"n": int(v["n"]), "avg": float(v["avg"]), "night": str(v.get("night", ""))} for k, v in got.items() if isinstance(v, dict)}
            except (ValueError, KeyError, TypeError, OSError):
                self.songs = {}  # a broken file only costs the crowd its memory

    @staticmethod
    def key(song: dict) -> str:
        return f"{song.get('title', '').strip().lower()}|{song.get('artist', '').strip().lower()}"

    def played(self, song: dict, avg: float, night: str) -> None:
        if not song.get("title"):
            return
        k = self.key(song)
        s = self.songs.pop(k, {"n": 0, "avg": 0.0, "night": ""})
        if s["night"] == night and s["n"]:
            s["avg"] = max(s["avg"], round(avg, 1))
        else:
            s = {"n": s["n"] + 1, "avg": round((s["avg"] * min(s["n"], 4) + avg) / (min(s["n"], 4) + 1), 1), "night": night}
        self.songs[k] = s  # the newest stands last
        while len(self.songs) > KEEP:
            self.songs.pop(next(iter(self.songs)))
        self.save()

    def of(self, song: dict, night: str = "") -> str:
        s = self.songs.get(self.key(song))
        if not s or s["night"] == night and s["n"] < 2:
            return ""
        return "favourite" if s["avg"] >= 66 else "sore" if s["avg"] < 32 and s["n"] > 1 else ""

    def save(self) -> None:
        if not self.path:
            return
        try:
            new = self.path.with_suffix(".new")
            new.write_text(json.dumps(self.songs, ensure_ascii=False))
            os.chmod(new, 0o600)
            os.replace(new, self.path)
        except OSError:
            pass
