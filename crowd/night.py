"""What makes a long night worth playing: it moves through chapters, things happen on the floor, regulars have their own stories,
there is always something to go for, and every fan you win brings new things to the show."""

from __future__ import annotations

import random

CHAPTERS = [(0, "Doors open"), (8, "Warming up"), (30, "Getting busy"), (60, "Peak time"), (120, "Deep in it"), (180, "Late crew"), (240, "Sunrise"), (300, "After party"), (420, "Still going")]

# what the show gains as fans add up
SHOW = [("confetti", "Confetti", 0), ("ball", "Beach ball", 0), ("smoke", "Smoke jets", 80), ("laser", "Lasers", 220), ("balloons", "Balloons", 450), ("sparks", "Sparks", 800), ("wall", "Light wall", 1300), ("fireworks", "Fireworks", 2200), ("gold", "Golden hour", 3600)]

# small scenes on the floor: name, seconds it takes, when it fits
SCENES = {
    "special": (12, lambda r, e: r.t > 90),
    "surf": (13, lambda r, e: r.hype > 66 and e["section"] in ("drop", "groove")), "conga": (20, lambda r, e: r.hype > 42 and e["section"] == "groove"), "ball": (18, lambda r, e: r.hype > 45 and e["section"] != "silence"),
    "circle": (12, lambda r, e: r.hype > 58 and e["section"] == "build"), "lights": (14, lambda r, e: e["section"] == "breakdown"), "wave": (9, lambda r, e: r.hype > 52 and e["section"] in ("groove", "breakdown")),
    "battle": (20, lambda r, e: r.hype > 48 and e["section"] == "groove"), "photo": (5, lambda r, e: r.hype > 40), "pizza": (22, lambda r, e: r.t > 1200), "cat": (24, lambda r, e: r.hype < 80), "sit": (10, lambda r, e: r.hype > 62 and e["section"] == "build"),
}

# each regular's own night: minutes in, how they must feel at least, what they say, and what happens
STORIES = {
    "couple": [(6, 0, "is it loud enough for you?", ""), (22, 40, "so... do you dance?", ""), (45, 50, "okay you're actually good", "hearts"), (80, 50, "holding hands now, don't look", "hearts"), (125, 55, "SHE SAID YES (to breakfast)", "hearts"), (190, 40, "ten dates to go till the wedding set", "hearts")],
    "drinks": [(5, 0, "back in a sec, just the line", ""), (28, 0, "line hasn't moved. good spot though", ""), (55, 0, "I am SECOND in line", ""), (82, 0, "they're out of ice", ""), (105, 35, "I GOT THE DRINK", "confetti"), (140, 0, "I dropped the drink", "")],
    "dad": [(7, 0, "just picking up the kids", ""), (25, 30, "one more song then", ""), (50, 40, "kids went home. I'm staying", ""), (85, 45, "bought the T-shirt", ""), (130, 40, "phone's off. don't tell your mother", ""), (200, 40, "I'm the last dad standing", "confetti")],
    "newbie": [(4, 0, "is it always this dark?", ""), (18, 35, "I nodded. was that right?", ""), (40, 45, "moved up a row!", ""), (70, 50, "I'm at the FRONT", "confetti"), (115, 50, "I'm never going home", ""), (170, 50, "showing a new guy how it's done", "hearts")],
    "night-nurse": [(10, 0, "one song, then bed", ""), (38, 35, "okay two songs", ""), (75, 40, "shift starts in six hours", ""), (120, 40, "shift starts in... let's not", ""), (185, 40, "sleep is a rumour", "")],
    "critic": [(12, 0, "opening a new note", ""), (42, 45, "first line's written", ""), (90, 50, "crossed out the word 'fine'", ""), (150, 55, "this is the headline", "confetti")],
    "surfer": [(9, 0, "still dripping, sorry", ""), (48, 35, "someone sat on my wax", ""), (100, 40, "dawn patrol in five hours", ""), (210, 40, "straight from here to the water", "")],
    "raver": [(15, 0, "bottle one of eight", ""), (50, 40, "bottle four. feeling hydrated", ""), (110, 45, "battery change on the glowsticks", ""), (180, 50, "bottle eight. I AM water", "confetti")],
    "birthday": [(8, 0, "did I say it's my birthday", ""), (35, 40, "everyone sing!", ""), (65, 45, "CAKE!", "confetti"), (180, 40, "technically it's not my birthday now", "")],
    "bedroom": [(20, 0, "watching the hands", ""), (60, 45, "I'm stealing that transition", ""), (135, 50, "selling my controller. can't top this", "")],
    "crew": [(16, 0, "matching shirts: activated", ""), (58, 45, "PYRAMID! PYRAMID!", ""), (62, 0, "no pyramid", ""), (145, 45, "one of us is asleep standing up", "")],
}


def _n(v: float) -> float:
    return max(0.0, min(1.0, v))


class Goal:
    def __init__(self, id: str, text: str, fans: int, look, need=lambda r: True):
        self.id, self.text, self.fans, self.look, self.need = id, text, fans, look, need


def _goals() -> list[Goal]:
    longest = lambda n: next((x for x in (30, 60, 90, 120, 180, 240, 300, 360, 480, 600) if x > n), 600)
    return [
        Goal("blend30", "Blend two songs for 30 seconds", 20, lambda m, r: _n(r.blended / 30)),
        Goal("blend60", "Blend two songs for a full minute", 35, lambda m, r: _n(r.blended / 60), lambda r: len(r.played) > 4),
        Goal("three", "Three smooth blends in a row", 30, lambda m, r: _n(m["row"] / 3)),
        Goal("five", "Five songs without the music stopping", 25, lambda m, r: _n((len(r.played) - m["songs0"]) / 5)),
        Goal("hold70", "Keep the mood over 70 for 4 minutes", 35, lambda m, r: _n(m["over70"] / 240)),
        Goal("lift", "Lift the room by 30", 25, lambda m, r: _n((r.hype - m["low"]) / 30), lambda r: r.hype < 62),
        Goal("peak90", "Hit a mood of 90", 35, lambda m, r: _n(r.hype / 90) if r.hype >= 90 else _n(r.hype / 90) * .97, lambda r: r.hype < 82),
        Goal("low", "Get them low, then let it drop", 30, lambda m, r: 1.0 if m["lowdrop"] else .5 if m["t"] - m["lowat"] < 25 else 0),
        Goal("genres", "Play three different genres", 25, lambda m, r: _n(len({p["genre"] for p in r.played[m["songs0"]:] if p["genre"]}) / 3)),
        Goal("cheers", "Earn six cheers", 25, lambda m, r: _n(m["cheers"] / 6)),
        Goal("pit", "Open the pit and let it drop", 25, lambda m, r: 1.0 if m.get("pitdrop") else .5 if r.pit is not None else 0),
        Goal("drops", "Land four drops", 20, lambda m, r: _n(m["drops"] / 4)),
        Goal("calm", "Ten minutes without a boo", 25, lambda m, r: _n(m["quiet"] / 600), lambda r: r.strict >= .2),
        Goal("faster", "Take them 6 BPM faster than you started", 30, lambda m, r: _n(((r.song.get("bpm") or 0) - m["bpm0"]) / 6) if m["bpm0"] else 0, lambda r: 0 < (r.song.get("bpm") or 0) < 160),
        Goal("quick", "Mix out of a song within two minutes", 20, lambda m, r: 1.0 if m["quickmix"] else 0),
        Goal("sad", "Win over someone who isn't feeling it", 30, lambda m, r: _n((r.feel.get(m["sad"], 0) - m["sad0"]) / 35) if m["sad"] else 0),
        Goal("long", "Keep the night going", 40, lambda m, r: _n(r.mins / m["until"]), lambda r: r.started is not None),
        Goal("scratch", "Scratch and let them hear it", 15, lambda m, r: _n(m["scratches"] / 3), lambda r: getattr(r, "hands", False)),
    ]


class Night:
    def __init__(self, fans: float = 0.0, seed: int | None = None):
        self.dice = random.Random(seed)
        self.fans, self.won = float(fans), 0.0
        self.chapter = ""
        self.goals: list[dict] = []
        self.done: list[str] = []
        self._recent: list[str] = []
        self._scene_at, self._last_scene = 70.0, []
        self._told: dict[str, int] = {}
        self._tell_at = 40.0
        self._all = {g.id: g for g in _goals()}
        self._events_seen = 0
        self._scenes = 0  # every fourth scene is the place's own surprise
        self._blends = 0
        self._row = 0
        self._next_goal = 12.0

    def show_things(self) -> list[dict]:
        return [{"id": i, "name": n, "at": a, "have": self.fans >= a} for i, n, a in SHOW]

    def _gain(self, n: float, room) -> None:
        before = self.fans
        self.fans += n
        self.won += n
        for i, name, at in SHOW:
            if before < at <= self.fans:
                room._emit("unlocked", what=i, name=name)

    def _memory(self, room) -> dict:
        sad = min(room.feel, key=room.feel.get) if room.feel else ""
        mins = room.mins
        return {"t": room.t, "songs0": max(0, len(room.played) - 1), "low": room.hype, "over70": 0.0, "row": 0, "lowat": -99.0, "lowdrop": False, "cheers": 0, "drops": 0, "quiet": 0.0, "bpm0": room.song.get("bpm") or 0, "quickmix": False,
                "scratches": 0, "sad": sad if room.feel.get(sad, 100) < 45 else "", "sad0": room.feel.get(sad, 0), "until": next((x for x in (30, 60, 90, 120, 180, 240, 300, 360, 480, 600) if x > mins + 8), 900)}

    def _new_goal(self, room) -> None:
        have = {g["id"] for g in self.goals}
        pool = [g for g in self._all.values() if g.id not in have and g.id not in self._recent[-6:] and g.need(room)]
        if not pool:
            return
        g = self.dice.choice(pool)
        m = self._memory(room)
        if g.id == "sad" and not m["sad"]:
            return
        text = g.text
        if g.id == "sad":
            from .people import PEOPLE
            text = f"Win over {next(p['name'] for p in PEOPLE if p['id'] == m['sad'])}"
        if g.id == "long":
            text = f"Keep going for {m['until'] // 60} hours" if m["until"] >= 120 else "Keep going for an hour" if m["until"] == 60 else f"Keep going for {m['until']} minutes"
        self.goals.append({"id": g.id, "text": text, "fans": g.fans, "far": 0.0, "m": m})

    def _look(self, room, dt: float, playing: bool, fresh: list[dict]) -> None:
        for g in self.goals:
            m = g["m"]
            m["t"] = room.t
            m["low"] = min(m["low"], room.hype)
            m["over70"] = m["over70"] + dt if room.hype > 70 and playing else 0.0 if room.hype < 66 else m["over70"]
            m["quiet"] += dt if playing else 0
            for e in fresh:
                k = e["kind"]
                if k == "drop":
                    m["drops"] += 1
                    m["lowdrop"] = m["lowdrop"] or room.t - m["lowat"] < 25
                elif k == "call" and e.get("what") == "low" and e.get("part", 0) > .5:
                    m["lowat"] = room.t
                elif k == "pit" and e.get("what") == "drop":
                    m["pitdrop"] = True
                elif k == "cheer":
                    m["cheers"] += 1
                elif k == "praise":
                    m["row"] += 1
                elif k in ("clash", "boo"):
                    m["row"] = 0
                    if k == "boo":
                        m["quiet"] = 0.0
                elif k == "silence" and room.started is not None:
                    m["songs0"] = len(room.played)
                elif k == "song" and len(room.played) > 1 and 20 < room.played[-1]["at"] - room.played[-2]["at"] < 125:
                    m["quickmix"] = True
                elif k == "move" and e.get("what") == "scratch":
                    m["scratches"] += 1
            g["far"] = round(self._all[g["id"]].look(m, room), 3)
        for g in [g for g in self.goals if g["far"] >= 1]:
            self.goals.remove(g)
            self.done.append(g["text"])
            self._recent.append(g["id"])
            room._emit("goal", text=g["text"], fans=g["fans"])
            self._gain(g["fans"], room)
            room._push(3, "you did it: " + g["text"][0].lower() + g["text"][1:])
            self._next_goal = room.t + 9

    def step(self, dt: float, room, ear: dict) -> None:
        playing = ear["section"] != "silence"
        fresh = [e for e in room.events if e["n"] > self._events_seen]
        if fresh:
            self._events_seen = fresh[-1]["n"]
        if room.started is None or room.resting:
            return
        mins = room.mins
        name = [n for a, n in CHAPTERS if mins >= a][-1]
        if name != self.chapter:
            self.chapter = name
            room._emit("chapter", name=name, first=mins < 1)
        if playing:
            self._gain(dt / 60 * (room.hype / 100) ** 1.3 * room.place["holds"] * room.fill / 28, room)
        self._look(room, dt, playing, fresh)
        if len(self.goals) < 3 and room.t > self._next_goal:
            self._new_goal(room)
            self._next_goal = room.t + (4 if len(self.goals) < 3 else 20)
        for g in list(self.goals):  # one that goes nowhere makes place for another
            if room.t - g["m"].get("since", g["m"].setdefault("since", room.t)) > 1200 and g["far"] < .5 and g["id"] != "long":
                self.goals.remove(g)
                self._recent.append(g["id"])
        if not playing:
            return
        if room.t > self._scene_at:
            fits = ["special"] if self._scenes % 4 == 1 and "special" not in self._last_scene and SCENES["special"][1](room, ear) else [k for k, (_, ok) in SCENES.items() if ok(room, ear) and k not in self._last_scene]
            if fits:
                k = self.dice.choice(fits)
                self._scenes += 1
                self._last_scene = (self._last_scene + [k])[-4:]
                room._emit("scene", what=k, secs=SCENES[k][0])
                self._scene_at = room.t + SCENES[k][0] + self.dice.uniform(45, 110) * (1.25 - room.hype / 200)
        if room.t > self._tell_at and room.t - room._talk > 5:
            due = [(k, s[self._told.get(k, 0)]) for k, s in STORIES.items() if self._told.get(k, 0) < len(s) and mins >= s[self._told.get(k, 0)][0] and room.feel.get(k, 0) >= s[self._told.get(k, 0)][1] * (.4 + .6 * room.strict)]
            if due:
                k, (_, _, text, what) = min(due, key=lambda d: d[1][0])
                if room.say("story", who=k, text=text, gap=5):
                    self._told[k] = self._told.get(k, 0) + 1
                    room._emit("story", who=k, what=what)
                    self._tell_at = room.t + self.dice.uniform(50, 100)

    def snapshot(self, room) -> dict:
        mins = room.mins
        nxt = next(((n, a) for _, n, a in SHOW if a > self.fans), None)
        return {"chapter": self.chapter, "minutes": round(mins, 1), "fans": int(self.fans), "won": int(self.won), "goals": [{k: g[k] for k in ("id", "text", "fans", "far")} for g in self.goals], "done": len(self.done), "next": {"name": nxt[0], "at": nxt[1]} if nxt else None, "things": self.show_things()}

    def keep(self) -> dict:
        return {"told": self._told, "done": self.done, "won": self.won, "chapter": self.chapter}

    def back(self, d: dict) -> None:
        self._told, self.done, self.won, self.chapter = {k: int(v) for k, v in d.get("told", {}).items()}, list(d.get("done", [])), float(d.get("won", 0)), d.get("chapter", "")


def review(recap: dict, fans: int, done: int) -> str:
    a, p, n, m = recap["average"], recap["peak"], len(recap["songs"]), recap["minutes"]
    first = "A night people will lie about having been at." if a > 72 else "A set that knew where it was going." if a > 58 else "Patient, uneven, and never dull." if a > 42 else "Brave. That is the word I settled on."
    size = f"{n} songs in {m // 60} h {m % 60} min" if m >= 60 else f"{n} songs in {m} minutes"
    best = f" The room peaked during {recap['best']['title']}." if recap.get("best") else ""
    lost = f" {recap['lost']['title']} emptied a few corners." if recap.get("lost") else ""
    end = " I nodded with my whole back." if p > 88 else " I would go again." if a > 50 else " I am told the next one is better."
    return f"{first} {size}, and {fans} new {'fan' if fans == 1 else 'fans'}.{best}{lost}{end}"
