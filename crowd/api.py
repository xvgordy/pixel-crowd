"""Everything the screens can ask for."""

from __future__ import annotations

import base64
import functools
import json
import os
import re
import threading
import time
from collections import deque
from datetime import datetime
from pathlib import Path

from .foresight import Foresight, group_chat
from .hands import NEUTRAL
from .memory import Memory
from .score import Score
from .brain import Brain, BrainProblem
from .album import Album
from .lasers import COLOURS, FIGS, Lasers
from .library import Library
from .people import PEOPLE
from .places import PlaceProblem, Sky, find
from .room import VENUES
from .screen import ScreenProblem
from .show import Show

VERSION = "1.1.0"
PUBLIC: list[str] = []
DEFAULTS = {"venue": "basement", "city": None, "ai": True, "source": "rekordbox", "calm": False, "welcomed": False, "auto": False, "strict": .4, "noise": 0.0, "closeups": False, "rig": .8, "tall": False, "late": 0}


class Problem(Exception):
    pass


def public(fn):
    PUBLIC.append(fn.__name__)

    @functools.wraps(fn)
    def call(self, *a):
        try:
            return {"ok": True, "data": fn(self, *a)}
        except (Problem, ScreenProblem, PlaceProblem, BrainProblem) as exc:
            return {"ok": False, "error": str(exc)}
        except Exception as exc:  # the window must never see a crash
            self.log(f"{fn.__name__}: {type(exc).__name__}: {exc}")
            return {"ok": False, "error": "Pixel Crowd could not do that. Try again."}
    return call


class Api:
    def __init__(self, folder: Path, secrets, show: Show | None = None):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        os.chmod(self.folder, 0o700)
        self.secrets = secrets
        self.settings = {**DEFAULTS, **self._load("settings.json", {})}
        self.sky = Sky()
        self.sky.set(self.settings["city"])
        self.show = show or Show(Library(), brain=Brain(lambda: self.secrets.get("nvidia_key")), sky=self.sky, log=self.log)
        self.show.log, self.show.sky = self.log, self.sky
        if self.settings["venue"] in VENUES:
            self.show.room.move_to(self.settings["venue"])
        self.show.room.strict = max(0.0, min(1.0, float(self.settings["strict"])))
        self.show.night.fans = float(self._load("career.json", {}).get("fans", 0))
        self.show.memory = self.show.room.memory = Memory(self.folder / "memory.json")
        self.show.ai_on = bool(self.settings["ai"])
        if self.show.brain:
            self.show.foresight = Foresight(self.folder / "foresight.json", self.show.brain.say)
        self.lasers, self.album = Lasers(self.folder / "lasers.json"), Album(self.folder / "photos")
        self._big, self.on_big = False, lambda: None

    def _load(self, name: str, default):
        try:
            return json.loads((self.folder / name).read_text())
        except (OSError, ValueError):
            return default

    def _save(self, name: str, data) -> None:
        tmp = self.folder / (name + ".new")
        tmp.write_text(json.dumps(data, ensure_ascii=False))
        os.chmod(tmp, 0o600)
        tmp.replace(self.folder / name)

    def log(self, text: str) -> None:
        try:
            f = self.folder / "log.txt"
            if f.exists() and f.stat().st_size > 400_000:
                f.replace(self.folder / "log.old.txt")
            with f.open("a") as h:
                h.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {str(text)[:300]}\n")
        except OSError:
            pass

    def begin(self) -> None:
        if self.settings["auto"]:  # it worked before, so listen again without being asked
            self.show.want_sound = self.settings["source"]
        self.show.start()
        threading.Thread(target=self._later, daemon=True).start()

    def _later(self) -> None:
        s, last = self.show, 0.0
        s.library.load()
        self._resume()
        while True:
            time.sleep(15)
            now = time.monotonic()
            try:
                self._keep_set()
                with s.lock:
                    new = any(d["loaded"] and not s.song_of(d)["id"] for d in s.decks)
                if now - last > (30 if new else 600 if s.playing else 45):  # reading the library is heavy: rarely while music plays
                    last = now
                    s.library.load()
            except Exception as exc:
                self.log(f"later: {type(exc).__name__}: {exc}")

    def _keep_set(self) -> None:
        with self.show.lock:
            r = self.show.room
            if not r.played or r.t == getattr(self, "_kept", None):
                return
            self._kept, data = r.t, json.loads(json.dumps({**r.keep(), "night": self.show.night.keep()}))
            fans = self.show.night.fans
        self._save("current.json", {**data, "saved": time.time()})
        self._save("career.json", {"fans": round(fans, 1)})

    def _resume(self) -> None:
        d = self._load("current.json", None)
        if not d or not d.get("played"):
            return
        if time.time() - d.get("saved", 0) < 1800:  # a short break: the same set goes on
            with self.show.lock:
                if not self.show.room.played:
                    self.show.room.back(d)
                    self.show.night.back(d.get("night", {}))
        else:
            from .room import Room
            old = Room(d["venue"] if d["venue"] in VENUES else "basement")
            old.back(d)
            r = old.recap()
            if r["minutes"] >= 5:
                when = datetime.fromtimestamp(d["saved"])
                self.album.close(when.strftime("%Y%m%d%H%M%S"))
                self._save("sets.json", ([{**r, "id": when.strftime("%Y%m%d%H%M%S"), "when": when.isoformat(timespec="minutes"), "city": "", "notes": []}] + self._load("sets.json", []))[:200])
            self.album.forget()
            (self.folder / "current.json").unlink(missing_ok=True)

    @public
    def state(self, since=0, step=None):
        s = self.show
        n = s.wait_step(int(step)) if step is not None else s.steps
        with s.lock:
            ds = []
            for d in s.decks:
                song = s.song_of(d) if d["loaded"] else {}
                ds.append({**d, "id": song.get("id", ""), "genre": song.get("genre", ""), "known": s.memory.of(song, s.room.night) if song else "", "secs": song.get("secs", 0), "playing": d["no"] in s.playing, "air": s.air.get(d["no"], 0), **({"pos": round(c["at"], 4), "age": round(time.monotonic() - c["t"], 4), "speed": round(c["speed"], 5)} if (c := s.clock.get(d["no"])) else {"pos": d["gone"] or 0, "age": 0, "speed": 1}), "cues": song.get("cues", []), "eq": {k: round(v, 2) for k, v in s.eq.get(d["no"], NEUTRAL).items()}, "own": song.get("own", 0)})
            lit = s.list.lights if time.monotonic() - s.list.lit_at < 3 else {"decks": {}, "fx": []}
            for d in ds:
                d["gear"] = {**d.get("gear", {}), **lit["decks"].get(d["no"], {})}
            fx = [{**f, **(lit["fx"][i] if i < len(lit["fx"]) else {})} for i, f in enumerate(s.fx)]
            return {"step": n, "fx": fx, "ear": s.now, "room": s.room.snapshot(), "night": s.night.snapshot(s.room), "exact": s.exact, "events": [e for e in s.room.events if e["n"] > int(since or 0)], "decks": ds, "cross": s.cross, "blend": None, "song": s.room.song, "heard": s.room.heard,
                    "sky": self.sky.snapshot(), "sound": {"kind": s.sound.kind, "detail": s.sound.detail, "problem": s.sound.problem, "live": bool(s.sound.kind) and time.monotonic() - s.sound.last < 1.5},
                    "screen": s.screen_problem, "flx4": s.flx4.connected, "ai": {"on": s.ai_on, "problem": s.ai_problem, "used": s.brain.used if s.brain else ""}}

    @public
    def pace(self, trip, picture):
        for k, v in (("round trip", trip), ("picture", picture)):
            self.show._times.setdefault(k, deque(maxlen=60)).append(max(0.0, min(9999.0, float(v))))
        return {}

    @public
    def people(self):
        return [{k: p[k] for k in ("id", "name", "about", "likes", "dislikes", "dance", "energy")} for p in PEOPLE]

    @public
    def songs(self, text="", playlist="", sort=""):
        return self.show.library.search(str(text or "")[:120], str(playlist or ""), str(sort or ""))

    @public
    def library(self):
        x = self.show.library
        return {"count": len(x.songs), "lists": [{"id": p["id"], "name": p["name"], "count": len(p["songs"])} for p in x.lists], "problem": x.problem}

    @public
    def next_up(self, mode="", _now=""):
        s = self.show
        with s.lock:
            now = s.library.by_id.get(s.room.song.get("id", "")) or (s.room.song if s.room.song.get("bpm") else None)
            now = {"id": "", **now} if now else None
            on = [s.song_of(d)["id"] for d in s.decks if d["loaded"]]
            return s.library.next_songs(now, s.room.taste(), [p["id"] for p in s.room.played if p["id"]] + [i for i in on if i] , lift={"up": 1.0, "down": -1.0}.get(mode, 0.0))

    @public
    def open_list(self):
        self.show.list_seen = time.monotonic()
        return self.show.list.snapshot()

    @public
    def look_allow(self):
        from .browse import ask_to_look
        ask_to_look()
        return {}

    @public
    def load(self, song_id, deck, sure=False, row=None):
        """Put a song on Deck 1 or 2. Deck 0 only highlights it in rekordbox, ready for the controller's Load button."""
        s = self.show
        song = None if row is not None else s.library.by_id.get(str(song_id))
        if row is None and not song:
            raise Problem("That song is not in your rekordbox library any more.")
        deck = int(deck)
        if deck not in (0, 1, 2):
            raise Problem("Choose Deck 1 or Deck 2.")
        if not s.rb.allowed():
            raise Problem("Pixel Crowd needs the Accessibility permission to load songs. Turn it on under Set up.")
        if s._busy.locked():
            raise Problem("Still loading the last one.")
        if deck in s.playing and not sure:
            return {"loaded": False, "ask": f"Deck {deck} is playing" + (" and the crowd can hear it" if s.air.get(deck, 0) > .12 else "") + "."}
        if row is not None:
            s.load_row(int(row), deck or None)
        else:
            s.load(song, deck or None)
        return {"loaded": True}

    @public
    def art(self, song_id):
        return self.show.library.art(str(song_id))

    @public
    def wave(self, song_id):
        return self.show.library.wave(str(song_id))

    @public
    def detail(self, song_id):
        d = self.show.library.detail(str(song_id))
        try:
            q = self.show.score(str(song_id)) or (Score(d) if d["low"] else None)
        except Exception:
            q = None
        return {**d, "drops": [[a, p] for a, p in q.drops] if q else []}

    @public
    def venues(self):
        return [{"id": k, "name": v["name"], "likes": [g for g, _ in sorted(v["likes"].items(), key=lambda x: -x[1])[:3]], "holds": v["holds"]} for k, v in VENUES.items()]

    @public
    def venue_set(self, venue):
        if venue not in VENUES:
            raise Problem("Pick a place from the list.")
        with self.show.lock:
            self.show.room.move_to(venue)
        self._keep(venue=venue)
        return {}

    @public
    def city_find(self, text):
        return find(text)

    @public
    def city_set(self, city):
        if city is not None:
            city = {"name": str(city["name"])[:80], "region": str(city.get("region", ""))[:120], "lat": max(-90, min(90, float(city["lat"]))), "lon": max(-180, min(180, float(city["lon"]))), "zone": str(city["zone"])[:60]}
        self.sky.set(city)
        self._keep(city=city)
        if city:
            self.sky.fresh()
        return self.sky.snapshot()

    def _keep(self, **more) -> None:
        self.settings.update(more)
        self._save("settings.json", self.settings)

    @public
    def call(self, what):
        with self.show.lock:
            if what not in self.show.room.CALLS:
                raise Problem("The crowd does not know that one.")
            return self.show.room.call(what, self.show.now)

    @public
    def effect(self, what):
        """Something from the show table: confetti, smoke, lasers. The crowd likes it at the right moment."""
        s = self.show
        with s.lock:
            thing = next((t for t in s.night.show_things() if t["id"] == what), None)
            if not thing:
                raise Problem("There is no such effect.")
            if not thing["have"]:
                raise Problem(f"{thing['name']} comes with {thing['at']} fans. You have {int(s.night.fans)}.")
            s.room.effect(what, s.now)
        return {}

    @public
    def setup(self):
        s = self.show
        app = None
        allowed = False
        try:
            allowed, app = s.rb.allowed(), s.rb.app()
        except Exception:
            pass
        try:
            from .browse import may_look
            look = may_look()
        except Exception:
            look = False
        return {"version": VERSION, "look": look, "list": s.list.problem, "rekordbox": app is not None, "allowed": allowed, "screen": s.screen_problem, "sound": {"kind": s.sound.kind, "detail": s.sound.detail, "problem": s.sound.problem}, "flx4": s.flx4.connected, "songs": len(s.library.songs),
                "library": s.library.problem, "key": self.secrets.is_set("nvidia_key"), "keys": "waiting" if self.secrets.waiting else "refused" if self.secrets.refused else None, "ai": s.ai_on, "ai_problem": s.ai_problem, "settings": self.settings}

    @public
    def allow(self):
        self.show.rb.allowed(ask=True)
        return {}

    @public
    def listen(self, kind):
        if kind == "off":
            self.show.want_sound = ""
            self.show.sound.stop()
            return {}
        if kind not in ("rekordbox", "mic", "practice"):
            raise Problem("Choose what the crowd should hear.")
        self.show.sound.start(kind)
        if self.show.sound.problem:
            raise Problem(self.show.sound.problem)
        self.show.want_sound = "" if kind == "practice" else kind
        if kind != "practice":
            self._keep(source=kind, auto=True)
        return {"detail": self.show.sound.detail}

    @public
    def key_set(self, key):
        key = str(key or "").strip()
        if not key or len(key) > 400 or re.search(r"\s", key):
            raise Problem("Paste the whole key, with no spaces.")
        old = self.secrets.get("nvidia_key")
        self.secrets.set("nvidia_key", key)
        why = self.show.brain.test()
        if "did not accept" in why:
            self.secrets.set("nvidia_key", old) if old else self.secrets.delete("nvidia_key")
            raise Problem(why)
        self.show.ai_at, self.show.ai_problem = 0.0, ""
        if self.show.foresight:
            self.show.foresight.again()
        return {"note": why}

    @public
    def key_remove(self):
        self.secrets.delete("nvidia_key")
        return {}

    @public
    def ai_set(self, on):
        self.show.room.strict = max(0.0, min(1.0, float(self.settings["strict"])))
        self.show.ai_on = bool(on)
        self._keep(ai=bool(on))
        return {}

    @public
    def keep(self, name, value):
        if name == "calm":
            self._keep(calm=bool(value))
        elif name == "strict":  # how critical the crowd is, 0 to 1
            v = round(max(0.0, min(1.0, float(value))), 2)
            with self.show.lock:
                self.show.room.strict = v
            self._keep(strict=v)
        elif name == "noise":
            self._keep(noise=round(max(0.0, min(1.0, float(value))), 2))
        elif name == "tall":  # big waves
            self._keep(tall=bool(value))
        elif name == "rig":  # lasers, smoke and fire, 0 to 1
            self._keep(rig=round(max(0.0, min(1.0, float(value))), 2))
        elif name == "late":  # how many thousandths of a second the sound takes to reach you
            self._keep(late=round(max(-60.0, min(300.0, float(value)))))
        elif name == "closeups":
            self._keep(closeups=bool(value))
        elif name == "welcomed":
            self._keep(welcomed=bool(value))
        else:
            raise Problem("There is no such setting.")
        return self.settings

    @public
    def big(self, on):
        if bool(on) != self._big:
            self._big = bool(on)
            self.on_big()
        return {}

    @public
    def report(self):
        text = self.show.rb.report() + "\ntiming\t" + json.dumps(self.show.timing)
        (self.folder / "window.txt").write_text(text)
        os.chmod(self.folder / "window.txt", 0o600)
        return {"parts": text.count("\n") + 1}

    @public
    def recap(self):
        with self.show.lock:
            return self.show.room.recap()

    @public
    def end_set(self):
        r = self.show.new_set()
        if r["minutes"] < 1 and len(r["songs"]) < 2:
            raise Problem("There is not enough of a set to keep yet.")
        from .night import review
        self._save("career.json", {"fans": round(self.show.night.fans, 1)})
        r = {**r, "review": review(r, r["fans"], r["done"]), "id": datetime.now().strftime("%Y%m%d%H%M%S"), "when": datetime.now().isoformat(timespec="minutes"), "city": self.sky.city["name"] if self.sky.city else "", "notes": []}
        self.album.close(r["id"])
        (self.folder / "current.json").unlink(missing_ok=True)
        self._save("sets.json", ([r] + self._load("sets.json", []))[:200])
        return r

    @public
    def sets(self):
        return self._load("sets.json", [])

    @public
    def set_notes(self, set_id):
        if not self.secrets.is_set("nvidia_key"):
            raise Problem("Paste your NVIDIA key under Set up first.")
        all_ = self._load("sets.json", [])
        r = next((x for x in all_ if x["id"] == set_id), None)
        if not r:
            raise Problem("That set is gone.")
        r["notes"] = self.show.brain.notes(r)
        self._save("sets.json", all_)
        if not r["notes"]:
            raise Problem("The AI had nothing useful to say about this one.")
        return r["notes"]

    def _song(self, song_id) -> dict:
        s = self.show.library.by_id.get(str(song_id))
        if not s:
            raise Problem("Lasers can only be changed for songs in your rekordbox library.")
        return s

    @public
    def laser_of(self, song_id):
        s = self.show.library.by_id.get(str(song_id))
        return {"made": self.lasers.of(s) if s else {}, "figs": list(FIGS), "colours": COLOURS}

    @public
    def laser_put(self, song_id, drop, show=None):
        return self.lasers.put(self._song(song_id), max(0, min(99, int(drop))), show)

    @public
    def photo(self, data, title, score):
        """The stage at a big drop. Only the best three of a night are kept."""
        head, _, body = str(data).partition(",")
        raw = base64.b64decode(body, validate=True) if head == "data:image/png;base64" and len(body) < 4_000_000 else b""
        if raw[:8] != b"\x89PNG\r\n\x1a\n":
            raise Problem("The picture could not be made.")
        with self.show.lock:
            r = self.show.room
            at, going = r.t - (r.played[0]["at"] if r.played else 0), bool(r.played)
        return {"kept": going and self.album.add(raw, str(title), max(0.0, min(200.0, float(score))), at)}

    @public
    def photos(self, set_id="now"):
        return self.album.pictures(str(set_id))

    @public
    def set_chat(self, set_id):
        """What the people text each other on the way home."""
        if not self.secrets.is_set("nvidia_key"):
            raise Problem("Paste your NVIDIA key under Set up first.")
        all_ = self._load("sets.json", [])
        r = next((x for x in all_ if x["id"] == set_id), None)
        if not r:
            raise Problem("That set is gone.")
        r["chat"] = group_chat(self.show.brain.say, r, PEOPLE)
        now = self._load("sets.json", [])  # asking takes a while, and another set may have been saved
        self._save("sets.json", [r if x["id"] == set_id else x for x in now])
        return r["chat"]

    @public
    def save_picture(self, name, data):
        """Puts a picture of the night in Pictures and shows it in Finder."""
        head, _, body = str(data).partition(",")
        raw = base64.b64decode(body, validate=True) if head == "data:image/png;base64" and len(body) < 40_000_000 else b""
        if raw[:8] != b"\x89PNG\r\n\x1a\n":
            raise Problem("The picture could not be made.")
        folder = self.pictures
        folder.mkdir(parents=True, exist_ok=True)
        clean = re.sub(r"[^\w .-]+", "", str(name)).strip(" .")[:60] or "Set"
        f = folder / f"{clean}.png"
        n = 2
        while f.exists():
            f, n = folder / f"{clean} {n}.png", n + 1
        f.write_bytes(raw)
        self.reveal(f)
        return {"name": f.name}

    pictures = Path.home() / "Pictures" / "Pixel Crowd"

    @staticmethod
    def reveal(f: Path) -> None:
        import subprocess
        subprocess.run(["/usr/bin/open", "-R", str(f)], check=False, timeout=10)

    @public
    def set_delete(self, set_id):
        self.album.forget(str(set_id))
        self._save("sets.json", [x for x in self._load("sets.json", []) if x["id"] != set_id])
        return {}

    @public
    def set_copy(self, set_id):
        r = next((x for x in self._load("sets.json", []) if x["id"] == set_id), None)
        if not r:
            raise Problem("That set is gone.")
        start = r["songs"][0]["at"] if r["songs"] else 0
        line = lambda s: f"{int((s['at'] - start) // 60):02d}:{int((s['at'] - start) % 60):02d}  " + " - ".join(x for x in (s["artist"], s["title"]) if x)
        return "\n".join(line(s) for s in r["songs"])


def make_bridge(api: Api):
    def method(name):
        target = getattr(api, name)

        def call(self, *args):
            args = list(args)
            while args and args[-1] is None:
                args.pop()
            return target(*args)
        call.__name__ = name
        return call
    return type("Bridge", (), {n: method(n) for n in PUBLIC})()
