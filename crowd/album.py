"""Pictures of the biggest drops of a night: three at most, kept next to the sets."""

from __future__ import annotations

import base64
import json
import os
import shutil
import threading
from pathlib import Path

MOST, NOW = 3, "now"


class Album:
    def __init__(self, folder: Path):
        self.folder, self._lock = folder, threading.Lock()

    def _list(self, night: str) -> list[dict]:
        try:
            got = json.loads((self.folder / night / "list.json").read_text())
            return [x for x in got if isinstance(x, dict) and {"file", "title", "score", "at"} <= set(x)]
        except (OSError, ValueError, TypeError):
            return []

    def add(self, raw: bytes, title: str, score: float, at: float) -> bool:
        """Keeps it when it is among the best three of this night, one for each song."""
        with self._lock:
            have, f = self._list(NOW), self.folder / NOW
            same = next((x for x in have if x["title"] == title), None)
            if same and same["score"] >= score or not same and len(have) >= MOST and min(x["score"] for x in have) >= score:
                return False
            out = same or (min(have, key=lambda x: x["score"]) if len(have) >= MOST else None)
            f.mkdir(parents=True, exist_ok=True)
            os.chmod(self.folder, 0o700)
            if out:
                have.remove(out)
                (f / out["file"]).unlink(missing_ok=True)
            used = {x["file"] for x in have}
            name = next(n for i in range(MOST + 1) if (n := f"{i}.png") not in used)
            (f / name).write_bytes(raw)
            have.append({"file": name, "title": title[:120], "score": round(score, 1), "at": round(at, 1)})
            (f / "list.json").write_text(json.dumps(have, ensure_ascii=False))
            return True

    def pictures(self, night: str) -> list[dict]:
        if not night.isalnum():
            return []
        out = []
        for x in sorted(self._list(night), key=lambda x: -x["score"]):
            try:
                out.append({"title": x["title"], "at": x["at"], "src": "data:image/png;base64," + base64.b64encode((self.folder / night / Path(str(x["file"])).name).read_bytes()).decode()})
            except OSError:
                continue
        return out

    def close(self, night: str) -> None:
        with self._lock:
            if (self.folder / NOW).is_dir() and night.isalnum():
                shutil.move(str(self.folder / NOW), str(self.folder / night))

    def forget(self, night: str = NOW) -> None:
        with self._lock:
            if night.isalnum():
                shutil.rmtree(self.folder / night, ignore_errors=True)
