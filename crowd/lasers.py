"""The laser shows you made yourself, one for each drop of a song. One small file on this Mac."""

from __future__ import annotations

import json
import os
import re
import threading
from pathlib import Path

from .memory import Memory

FIGS = ("own", "fan", "swap", "scissors", "tunnel", "rain", "wave", "bunch", "star", "sheet")
COLOURS = {"red": "#ff3b57", "orange": "#ff8a3b", "gold": "#ffd23b", "lime": "#b6ff3b", "green": "#4fff8a", "mint": "#4fffd2", "ice": "#4fd8ff", "blue": "#4f7dff", "violet": "#a06bff", "pink": "#ff4fc3", "white": "#f2f4ff"}


def _names(v, allowed, most: int) -> list[str]:
    return list(dict.fromkeys(x for x in v if isinstance(x, str) and x in allowed))[:most] if isinstance(v, (list, tuple)) else []


def _num(v, lo: float, hi: float, usual: float) -> float:
    return round(max(lo, min(hi, float(v))), 2) if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v else usual


def tidy(show) -> dict | None:
    if not isinstance(show, dict):
        return None
    text = re.sub(r"[^A-Z0-9 !?]", "", str(show.get("text") or "").upper())
    return {"figs": _names(show.get("figs"), FIGS, 4) or ["own"], "colours": _names(show.get("colours"), COLOURS, 3) or ["green"], "speed": _num(show.get("speed"), .25, 2, 1.0), "beams": int(_num(show.get("beams"), 2, 12, 7)), "seed": int(_num(show.get("seed"), 0, 999999, 0)), "text": " ".join(text.split())[:12]}


class Lasers:
    def __init__(self, path: Path | None = None):
        self.path, self._lock = path, threading.Lock()
        self.made: dict[str, dict[str, dict]] = {}
        try:
            got = json.loads(path.read_text()) if path and path.is_file() else {}
            self.made = {str(k): {n: t for n, s in v.items() if str(n).isdigit() and (t := tidy(s))} for k, v in got.items() if isinstance(v, dict)}
        except (ValueError, AttributeError, OSError):
            pass

    def of(self, song: dict) -> dict[str, dict]:
        with self._lock:
            return dict(self.made.get(Memory.key(song), {}))

    def put(self, song: dict, drop: int, show) -> dict[str, dict]:
        """Without a show the drop goes back to its automatic one."""
        k, new = Memory.key(song), tidy(show) if show else None
        with self._lock:
            mine = self.made.pop(k, {})
            mine.pop(str(int(drop)), None)
            if new:
                mine[str(int(drop))] = new
            if mine:
                self.made[k] = mine
            while len(self.made) > 3000:
                self.made.pop(next(iter(self.made)))
            text = json.dumps(self.made, ensure_ascii=False)
            if self.path:
                tmp = self.path.with_suffix(".new")
                tmp.write_text(text)
                os.chmod(tmp, 0o600)
                os.replace(tmp, self.path)
            return dict(mine)
