"""Reads rekordbox's own window through macOS Accessibility: what is loaded, the time, the faders. It only looks.

Loading a song uses the same search box, song list and shortcut you would use by hand.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Any

APP = "com.pioneerdj.rekordboxdj"
TIME = re.compile(r"-?\d{1,2}:\d{2}(?:\.\d)?")
FOUND = re.compile(r"\((\d[\d,.]*)\s*[Tt]racks?\)")


class ScreenProblem(Exception):
    pass


@dataclass
class Node:
    role: str
    x: float
    y: float
    w: float
    h: float
    value: Any = None
    title: str = ""
    lo: float | None = None
    hi: float | None = None
    ref: Any = field(default=None, repr=False)

    @property
    def text(self) -> str:
        return str(self.value).strip() if isinstance(self.value, str) else ""

    def level(self) -> float | None:
        try:
            v = float(self.value)
        except (TypeError, ValueError):
            m = re.search(r"-?\d+(?:\.\d+)?", str(self.value or ""))
            if not m:
                return None
            v = float(m[0])
        lo, hi = (self.lo, self.hi) if self.lo is not None and self.hi is not None and self.hi > self.lo else (0.0, 1.0 if 0 <= v <= 1 else 100.0 if v <= 100 else 127.0)
        return max(0.0, min(1.0, (v - lo) / (hi - lo)))


def _near(a: float, b: float, d: float) -> bool:
    return abs(a - b) <= d


def layout(nodes: list[Node]) -> dict:
    """Which part of the window is which, found by shape and position, so it holds at any window size."""
    text = [n for n in nodes if n.role == "AXStaticText"]
    slide = [n for n in nodes if n.role == "AXSlider"]
    decks = []
    titles = sorted((n for n in text if n.w >= 200 and 14 <= n.h <= 26 and n.x >= 20 and n.x + n.w > 100), key=lambda n: (round(n.y / 40), n.x))
    for t in titles:
        under = sorted((n for n in text if 12 <= n.y - t.y <= 30 and t.x - 32 <= n.x <= t.x + t.w + 130 and n is not t), key=lambda n: n.x)
        left = [n for n in under if n.x < t.x + 235]
        times = [n for n in under if n.x >= t.x + 235]
        if len(left) < 2 or len(times) < 2:
            continue
        number = next((n for n in text if n.w <= 20 and n.h <= 20 and n.x < t.x and t.x - n.x < 90 and _near(n.y, t.y, 14)), None)
        no = int(number.text) if number is not None and number.text.isdigit() else len(decks) + 1
        decks.append({"no": no, "title": t, "artist": left[0], "bpm": left[1] if len(left) > 1 else None, "key": left[2] if len(left) > 2 else None, "times": times})
    decks.sort(key=lambda d: d["no"])
    # the speed it really plays at stands in the middle of the wheel: a box to type in, or plain text while Beat Sync drives the deck
    for d in decks:
        near = [n for n in nodes if n.role in ("AXTextArea", "AXStaticText") and 36 <= n.w <= 80 and 17 <= n.h <= 34 and 60 < n.y - d["title"].y < 260 and re.fullmatch(r"\s*\d{2,3}(\.\d+)?\s*", n.text or "x")]
        side = [n for n in near if d["title"].x - 40 <= n.x <= d["title"].x + 620]
        d["speed"] = min(side, key=lambda n: n.x) if side else None
    for d in decks:
        t = d["title"]
        d["sync"] = next((n for n in nodes if n.role == "AXButton" and "SYNC" in n.title and "BEAT" in n.title and abs(n.y - t.y) < 14 and t.x < n.x < t.x + 640), None)
        # the key it sounds in now, which Key Sync and Key Shift change
        d["tuned"] = next((n for n in nodes if n.role == "AXButton" and n.w <= 40 and n.h <= 18 and 10 < n.y - t.y < 40 and t.x + 300 < n.x < t.x + 640 and re.fullmatch(r"(1[0-2]|[1-9])[ABab]|[A-G][#b♯♭]?m?", str(n.value or "").strip())), None)
    cross = next((n for n in slide if n.w > n.h * 2.2 and n.w >= 60), None)
    if cross is not None and cross.hi is None:
        cross.lo, cross.hi = -10.0, 10.0  # rekordbox does not say so itself
    for n in slide:
        if n.h > n.w * 1.5 and n.hi is None:
            n.lo, n.hi = 0.0, 100.0
    faders = sorted((n for n in slide if n.h > n.w * 1.5 and n.h >= 35), key=lambda n: n.x)
    knobs = [n for n in slide if _near(n.w, n.h, 5)]
    mixer = {}
    for i, f in enumerate(faders[:4]):
        col = sorted((k for k in knobs if _near(k.x + k.w / 2, f.x + f.w / 2, 8) and k.y < f.y), key=lambda k: k.y)[-4:]
        mixer[i + 1] = {"fader": f, **{n: k for n, k in zip(("trim", "high", "mid", "low"), col)}}
    fx = _gear(nodes, decks, faders, knobs, text)
    search = next((n for n in sorted(nodes, key=lambda n: -n.y) if n.role in ("AXTextArea", "AXTextField", "AXSearchField") and n.w >= 80 and n.h <= 34), None)
    count = next((n for n in text if FOUND.search(n.text)), None)
    return {"decks": decks, "cross": cross, "mixer": mixer, "search": search, "count": count, "fx": fx}


def _gear(nodes: list[Node], decks: list[dict], faders: list[Node], knobs: list[Node], text: list[Node]) -> list[dict]:
    """What a controller without a screen cannot show: loop length, quantize, slip, key lock, tempo range, knobs, and the effects."""
    fx: list[dict] = []
    if len(decks) != 2 or len(faders) < 2:
        return fx
    left, right = faders[0].x, faders[1].x + faders[1].w
    buttons = [n for n in nodes if n.role in ("AXButton", "AXPopUpButton")]
    for d, col in zip(decks, faders):
        y = d["title"].y
        mine = lambda n: (n.x + n.w < left) if d is decks[0] else (n.x > right)
        named = lambda t, lo, hi: next((n for n in buttons if n.title.strip() == t and mine(n) and lo < n.y - y < hi), None)
        d["gear"] = {"loop": next((n for n in buttons if mine(n) and 45 <= n.w <= 100 and 24 <= n.h <= 44 and 80 < n.y - y < 260 and re.fullmatch(r"\d+(/\d+)?", str(n.value or n.title).strip())), None),
                     "slip": named("SLIP", 80, 300), "quantize": named("Q", 80, 300), "lock": named("MT", 80, 300), "master": named("MASTER", 0, 60),
                     "range": next((n for n in text if mine(n) and 80 < n.y - y < 300 and re.fullmatch(r"±\s?\d+|WIDE", n.text)), None),
                     **{t.lower(): named(t, 80, 200) for t in ("VOCAL", "INST", "DRUMS")}}
        d["knobs"] = []
        for k in sorted((k for k in knobs if _near(k.x + k.w / 2, col.x + col.w / 2, 8) and k.y < col.y), key=lambda k: k.y)[-4:]:
            t = next((n.text or n.title for n in nodes if n.role in ("AXStaticText", "AXButton") and 6 <= n.h <= 14 and _near(n.x + n.w / 2, k.x + k.w / 2, 8) and 14 < n.y - k.y < 28), "")
            d["knobs"].append((t.strip().upper(), k))
    top, half = decks[0]["title"].y, (left + right) / 2
    for side in (0, 1):
        here = lambda n: n.y < top - 90 and (n.x >= half) == bool(side)
        beat = next((n for n in sorted(text, key=lambda n: n.x) if here(n) and n.text == "BEAT"), None)
        if beat is None:
            continue
        name = next((n for n in sorted(buttons, key=lambda n: n.x) if here(n) and 50 <= n.w <= 110 and n.title.strip() and 18 < beat.y - n.y < 40 and _near(n.x, beat.x, 70)), None)
        size = next((n for n in text if here(n) and 6 < n.y - beat.y < 24 and _near(n.x, beat.x, 30) and re.fullmatch(r"\d+(/\d+)?", n.text)), None)
        if name is not None:
            fx.append({"name": name, "beats": size, "to": {t: next((n for n in buttons if here(n) and n.title == "channelSelectButton" + t), None) for t in ("1", "2", "Master")}})
    return fx


def _seconds(parts: list[Node]) -> tuple[float | None, float | None]:
    joined = "".join(n.text for n in parts).replace(" ", "")
    got = TIME.findall(joined)
    out = {}
    for g in got:
        m, s = g.lstrip("-").split(":")
        out["left" if g.startswith("-") else "gone"] = int(m) * 60 + float(s)
    return out.get("left"), out.get("gone")


def decks(found: dict) -> list[dict]:
    out = []
    for d in found["decks"]:
        title = d["title"].text
        on = bool(title) and not title.lower().startswith("not loaded")
        num = re.search(r"\d+(?:\.\d+)?", d["bpm"].text) if d["bpm"] else None
        left, gone = _seconds(d["times"])
        mix = found["mixer"].get(d["no"], {})
        own = float(num[0]) if on and num else 0.0
        fast = re.search(r"\d+(?:\.\d+)?", d["speed"].text) if d.get("speed") else None
        now = float(fast[0]) if on and fast and own and .5 < float(fast[0]) / own < 2 else own
        g, off, knobs = d.get("gear") or {}, [], []
        for name, k in d.get("knobs", []):
            try:
                v = float(k.value)
            except (TypeError, ValueError):
                continue
            if name and (k.lo is None or k.hi is None):
                knobs.append([name, round(v, 2)])
            if name and abs(v) >= .5 and (k.lo is None or k.hi is None):  # where no scale is given, 0 is the middle
                off.append([name, round(v, 1)])
        gear = {"loop": (g["loop"].text or g["loop"].title.strip()) if g.get("loop") else "", "slip": str(g["slip"].value) == "On" if g.get("slip") else None, "range": g["range"].text if g.get("range") else "", "knobs": off}
        out.append({"no": d["no"], "eq": knobs, "gear": gear, "loaded": on, "title": title if on else "", "artist": d["artist"].text if on else "", "bpm": now, "own": own, "key": ((d["tuned"].text if d.get("tuned") else "") or (d["key"].text if d["key"] else "")) if on else "",
                    "sync": bool(d.get("sync")) and str(d["sync"].value) == "On", "left": left if on else None, "gone": gone if on else None, **{k: mix[k].level() if k in mix else None for k in ("fader", "trim", "high", "mid", "low")}})
    return out


class Rekordbox:
    def __init__(self):
        self.found: dict | None = None
        self._scan_at = 0.0
        self._size = None
        self._bare: tuple = ()
        self._synced: tuple = ()
        self._names: tuple = ()
        self._again: list[float] = []

    @staticmethod
    def warm() -> None:
        """Python fetches each macOS function the first time it is used, and two threads doing that at once trip over each other. So fetch them all now."""
        import ApplicationServices as A
        import Quartz as Q
        for n in ("AXUIElementCreateApplication", "AXUIElementCreateSystemWide", "AXUIElementCopyElementAtPosition", "AXUIElementCopyAttributeValue", "AXUIElementCopyMultipleAttributeValues", "AXUIElementSetAttributeValue", "AXUIElementPerformAction", "AXUIElementGetPid",
                  "AXUIElementSetMessagingTimeout", "AXValueGetValue", "AXIsProcessTrustedWithOptions", "kAXTrustedCheckOptionPrompt", "kAXValueCGPointType", "kAXValueCGSizeType"):
            getattr(A, n)
        for n in ("CGWindowListCopyWindowInfo", "CGWindowListCreateImage", "CGRectMake", "CGRectNull", "CGImageGetWidth", "CGImageGetHeight", "CGImageGetBytesPerRow", "CGImageGetDataProvider", "CGDataProviderCopyData", "kCGWindowImageNominalResolution", "kCGWindowImageBestResolution"):
            getattr(Q, n)

    @staticmethod
    def allowed(ask: bool = False) -> bool:
        import ApplicationServices as A
        return bool(A.AXIsProcessTrustedWithOptions({A.kAXTrustedCheckOptionPrompt: ask}))

    @staticmethod
    def app():
        import AppKit
        got = AppKit.NSRunningApplication.runningApplicationsWithBundleIdentifier_(APP)
        return got[0] if got else None

    # reading
    def _attrs(self, ref, names):
        import ApplicationServices as A
        err, vals = A.AXUIElementCopyMultipleAttributeValues(ref, names, 0, None)
        return list(vals) if err == 0 and vals is not None else [None] * len(names)

    @staticmethod
    def _pair(v, kind):
        import ApplicationServices as A
        if v is None:
            return None
        try:
            ok, out = A.AXValueGetValue(v, kind, None)
            return out if ok else None
        except Exception:
            return None

    def _node(self, ref) -> tuple[Node, list]:
        import ApplicationServices as A
        role, pos, size, value, title, lo, hi, kids = self._attrs(ref, ["AXRole", "AXPosition", "AXSize", "AXValue", "AXTitle", "AXMinValue", "AXMaxValue", "AXChildren"])
        p, s = self._pair(pos, A.kAXValueCGPointType), self._pair(size, A.kAXValueCGSizeType)
        num = lambda v: float(v) if isinstance(v, (int, float)) else None
        plain = value if isinstance(value, (str, int, float)) else None
        name = title if isinstance(title, str) else ""
        n = Node(str(role or ""), p.x if p else 0, p.y if p else 0, s.width if s else 0, s.height if s else 0, plain if plain not in (None, "") or not name else name, name, num(lo), num(hi), ref)
        return n, list(kids) if isinstance(kids, (list, tuple)) or hasattr(kids, "__len__") and not isinstance(kids, str) else []

    def window(self):
        import ApplicationServices as A
        app = self.app()
        if app is None:
            raise ScreenProblem("rekordbox is not open.")
        root = A.AXUIElementCreateApplication(app.processIdentifier())
        A.AXUIElementSetMessagingTimeout(root, 1.0)
        err, wins = A.AXUIElementCopyAttributeValue(root, "AXWindows", None)
        if err or not wins:
            raise ScreenProblem("rekordbox has no window open." if not err else "macOS does not let Pixel Crowd read rekordbox yet.")
        sized = [(self._node(w)[0], w) for w in wins]
        return max(sized, key=lambda x: x[0].w * x[0].h)

    def scan(self, limit: int = 6000) -> list[Node]:
        top, ref = self.window()
        out, todo = [], [ref]
        stop = time.monotonic() + 6
        while todo and len(out) < limit and time.monotonic() < stop:
            n, kids = self._node(todo.pop())
            n.x, n.y = n.x - top.x, n.y - top.y
            out.append(n)
            todo.extend(reversed(kids))
        self.corner, self._size = (top.x, top.y), (top.w, top.h)
        out += self._panel(out)
        return out

    def _walk(self, ref, limit: int = 4000, secs: float = 2.0) -> list[Node]:
        out, todo, stop = [], [ref], time.monotonic() + secs
        while todo and len(out) < limit and time.monotonic() < stop:
            n, kids = self._node(todo.pop())
            n.x, n.y = n.x - self.corner[0], n.y - self.corner[1]
            out.append(n)
            todo.extend(reversed(kids))
        return out

    def _panel(self, known: list[Node]) -> list[Node]:
        """The song list is a part of its own that the window does not mention. It is found by asking what is at its place."""
        import ApplicationServices as A
        app = self.app()
        if app is None:
            raise ScreenProblem("rekordbox is not open.")
        root = A.AXUIElementCreateApplication(app.processIdentifier())
        for fy in (.8, .9, .7):
            err, ref = A.AXUIElementCopyElementAtPosition(root, self.corner[0] + self._size[0] * .3, self.corner[1] + self._size[1] * fy, None)
            for _ in range(8):  # up to the part just under the window
                if err or ref is None:
                    break
                err, up = A.AXUIElementCopyAttributeValue(ref, "AXParent", None)
                if err or up is None or str(self._attrs(up, ["AXRole"])[0]) in ("AXWindow", "AXApplication"):
                    break
                ref = up
            if err or ref is None:
                continue
            n, _ = self._node(ref)
            x, y = n.x - self.corner[0], n.y - self.corner[1]
            if n.w > 200 and not any(k.role == n.role and _near(k.x, x, 1) and _near(k.y, y, 1) and _near(k.w, n.w, 1) and _near(k.h, n.h, 1) for k in known):
                return self._walk(ref)
        return []

    def _refresh(self) -> int:
        import ApplicationServices as A
        f = self.found
        live = [d[k] for d in f["decks"] for k in ("title", "artist", "bpm", "key", "speed", "sync", "tuned") if d.get(k)] + [n for d in f["decks"] for n in d["times"]] + [n for m in f["mixer"].values() for n in m.values()]
        live += [n for n in (f["cross"], f["count"]) if n]
        live += [n for d in f["decks"] for k, n in (d.get("gear") or {}).items() if n and k in ("loop", "slip", "range")] + [n for x in f.get("fx", []) for n in (x["name"], x["beats"]) if n]
        gone = 0
        for n in live:
            err, v = A.AXUIElementCopyAttributeValue(n.ref, "AXValue", None)
            if err and n.title:  # some buttons have only a title, such as an effect's name or a loop's length
                err, v = A.AXUIElementCopyAttributeValue(n.ref, "AXTitle", None)
            if err:
                gone += 1
                for d in f["decks"]:
                    if d.get("speed") is n:
                        d["speed"] = None
            else:
                n.value = v if isinstance(v, (str, int, float)) and v != "" else n.value if not isinstance(v, str) else ""
        return gone

    def place(self, ref) -> tuple[float, float, float, float] | None:
        """Where one part is now, counted from the window's corner. One question instead of five hundred."""
        import ApplicationServices as A
        pos, size = self._attrs(ref, ["AXPosition", "AXSize"])
        p, s = self._pair(pos, A.kAXValueCGPointType), self._pair(size, A.kAXValueCGSizeType)
        return (p.x - self.corner[0], p.y - self.corner[1], s.width, s.height) if p and s else None

    def read(self) -> dict:
        """The decks and the mixer now. The window is searched again when it has changed or every 20 seconds."""
        now = time.monotonic()
        if self.found is None or now - self._scan_at > 20 or not self.found["decks"]:
            self.found, self._scan_at = layout(self.scan()), now
        if self._refresh() > 2:  # rekordbox redrew something: find the parts again at once, and only give up when that does not help
            self.found, self._scan_at = layout(self.scan()), now
            if not self.found["decks"] or self._refresh() > 2:
                self.found = None
                raise ScreenProblem("rekordbox changed its window. Looking again.")
        names = tuple(d["title"].text for d in self.found["decks"])
        if names != self._names:  # a new song brings new parts with it, some of them a moment later
            self._names, self._again = names, [now + .15, now + .6]
        if self._again and now >= self._again[0]:
            self._again.pop(0)
            self.found, self._scan_at = layout(self.scan()), now
        # a deck that was empty gets new parts when a song arrives, such as the speed in its wheel: look again at once
        bare = tuple(d["no"] for d in self.found["decks"] if not d.get("speed") and d["title"].text and not d["title"].text.lower().startswith("not loaded"))
        synced = tuple(str(d["sync"].value) if d.get("sync") else "" for d in self.found["decks"])
        if synced != self._synced and now - self._scan_at > .4:  # with sync the number in the wheel is another part of the window
            self._synced = synced
            self.found, self._scan_at = layout(self.scan()), now
        elif bare and now - self._scan_at > (1.0 if bare != self._bare else 6.0):
            self._bare = bare
            self.found, self._scan_at = layout(self.scan()), now
        elif not bare:
            self._bare = ()
        c = self.found["cross"]
        return {"decks": decks(self.found), "cross": c.level() if c else None, "fx": [{"name": f["name"].text or f["name"].title.strip(), "beats": f["beats"].text if f["beats"] else ""} for f in self.found.get("fx", [])]}

    def levels(self, knobs: bool = True) -> dict | None:
        """Only what hands move. The faders alone take a quarter of a thousandth of a second, so they can be asked all the time."""
        import ApplicationServices as A
        if not self.found:
            return None
        f = self.found
        live = [m["fader"] for m in f["mixer"].values() if m.get("fader")] + ([k for d in f["decks"] for _, k in d.get("knobs", [])] if knobs else []) + ([f["cross"]] if f["cross"] else [])
        for n in live:
            err, v = A.AXUIElementCopyAttributeValue(n.ref, "AXValue", None)
            if err:
                return None
            if isinstance(v, (str, int, float)) and v != "":
                n.value = v
        eq = {}
        for d in f["decks"] if knobs else []:
            out = []
            for name, k in d.get("knobs", []):
                try:
                    if name and (k.lo is None or k.hi is None):
                        out.append([name, round(float(k.value), 2)])
                except (TypeError, ValueError):
                    pass
            eq[d["no"]] = out
        return {"cross": f["cross"].level() if f["cross"] else None, "faders": {no: m["fader"].level() for no, m in f["mixer"].items() if m.get("fader")}, "eq": eq}

    def clocks(self) -> list[tuple[int, float | None]] | None:
        """Only where each deck is in its song. Takes a thousandth of a second, so it can be asked all the time."""
        import ApplicationServices as A
        if not self.found:
            return None
        out = []
        for d in self.found["decks"]:
            for n in d["times"]:
                err, v = A.AXUIElementCopyAttributeValue(n.ref, "AXValue", None)
                if err:
                    return None
                n.value = v if isinstance(v, str) else n.value
            out.append((d["no"], _seconds(d["times"])[1]))
        return out

    # doing
    def _keys(self, pid: int, code: int, shift: bool = False) -> None:
        import Quartz as Q
        for down in (True, False):
            e = Q.CGEventCreateKeyboardEvent(None, code, down)
            flags = (Q.kCGEventFlagMaskShift if shift else 0) | (Q.kCGEventFlagMaskNumericPad | Q.kCGEventFlagMaskSecondaryFn if code in (123, 124) else 0)
            Q.CGEventSetFlags(e, flags)
            Q.CGEventPostToPid(pid, e)
            time.sleep(.02)

    def _click(self, x: float, y: float) -> None:
        import Quartz as Q
        back = Q.CGEventGetLocation(Q.CGEventCreate(None))
        for kind in (Q.kCGEventMouseMoved, Q.kCGEventLeftMouseDown, Q.kCGEventLeftMouseUp):
            Q.CGEventPost(Q.kCGHIDEventTap, Q.CGEventCreateMouseEvent(None, kind, (x, y), Q.kCGMouseButtonLeft))
            time.sleep(.03)
        Q.CGWarpMouseCursorPosition(back)

    def _type(self, node: Node, text: str) -> None:
        import ApplicationServices as A
        A.AXUIElementSetAttributeValue(node.ref, "AXFocused", True)
        if A.AXUIElementSetAttributeValue(node.ref, "AXValue", text):
            raise ScreenProblem("rekordbox's search box did not take the song name.")

    def _shape(self) -> tuple[dict | None, Node | None, list[Node]]:
        from .browse import shape
        nodes = self.scan()
        boxes = [n for n in nodes if n.role in ("AXTextArea", "AXTextField", "AXSearchField") and n.w >= 80 and n.h <= 34]
        box = max(boxes, key=lambda n: n.y) if boxes else None
        icons = sorted((n for n in nodes if n.role == "AXButton" and box is not None and n.x < 28 and 14 <= n.w <= 24 and abs(n.w - n.h) < 3 and n.y > box.y + 8), key=lambda n: n.y)
        return shape(nodes), box, icons

    def _search(self, pid: int, box: Node, text: str, expect: int) -> dict | None:
        self._type(box, text)
        self._keys(pid, 36)
        end, last, same = time.monotonic() + 2.2, -1, 0
        got = None
        while time.monotonic() < end:
            time.sleep(.13)
            got = self._shape()[0]
            n = got["count"] if got else 0
            if 0 < n <= max(1, expect):
                return got
            same = same + 1 if n == last else 0
            last = n
            if same >= 5:
                break
        return got if last > 0 else None

    @staticmethod
    def _in_front() -> int:
        import ApplicationServices as A
        err, ref = A.AXUIElementCopyAttributeValue(A.AXUIElementCreateSystemWide(), "AXFocusedApplication", None)
        if err or ref is None:
            return 0
        err, pid = A.AXUIElementGetPid(ref, None)
        return 0 if err else int(pid)

    def _raise(self, pid: int) -> None:
        import ApplicationServices as A
        A.AXUIElementSetAttributeValue(A.AXUIElementCreateApplication(pid), "AXFrontmost", True)

    def _front(self):
        import AppKit
        import ApplicationServices as A
        app = self.app()
        if app is None:
            raise ScreenProblem("rekordbox is not open.")
        pid, me = app.processIdentifier(), self._in_front()
        app.activateWithOptions_(AppKit.NSApplicationActivateIgnoringOtherApps)
        self._raise(pid)
        A.AXUIElementPerformAction(self.window()[1], "AXRaise")
        end = time.monotonic() + 1.6
        while self._in_front() != pid:
            if time.monotonic() > end:
                raise ScreenProblem("rekordbox did not come to the front. Click its window once, then try again.")
            time.sleep(.04)
        time.sleep(.15)
        return pid, me

    def _choose(self, s: dict, row: int) -> None:
        import ApplicationServices as A
        x, y = self.corner[0] + s["cols"]["title"][0] + 12, self.corner[1] + s["y0"] + (row + .5) * s["row"]
        err, ref = A.AXUIElementCopyElementAtPosition(A.AXUIElementCreateSystemWide(), x, y, None)
        owner = A.AXUIElementGetPid(ref, None) if not err and ref is not None else (1, 0)
        if owner[0] or owner[1] != self.app().processIdentifier():  # never click in another program
            raise ScreenProblem("Something covers rekordbox's song list. Move it aside, then try again.")
        self._click(x, y)
        time.sleep(.14)

    def _back(self, pid: int, me: int) -> None:
        if me and me != pid:
            self._raise(me)

    def load(self, title: str, query: str, expect: int, deck: int | None, wait: float = 9.0, tab: int | None = None) -> None:
        """Find the song in rekordbox and put it on deck 1 or 2, then put the list back as it was.
        Without a deck the song is only highlighted there, so that the controller's own Load button takes it."""
        import ApplicationServices as A
        s, box, icons = self._shape()
        if box is None:
            raise ScreenProblem("Show the song list in rekordbox, then try again.")
        before, moved = box.text, False
        pid, me = self._front()
        try:
            got = self._search(pid, box, query, expect)
            if got is None and icons:  # not in the open list: look in the whole collection
                self._type(box, before)
                self._keys(pid, 36)
                A.AXUIElementPerformAction(icons[0].ref, "AXPress")
                moved = True
                time.sleep(.5)
                _, box2, _ = self._shape()
                box, before = box2 or box, (box2 or box).text
                got = self._search(pid, box, query, expect)
            if got is None:
                raise ScreenProblem("rekordbox did not find that song. In rekordbox choose Collection, then All, and try again.")
            if got["count"] > max(1, expect):
                raise ScreenProblem("Several songs have that name. Choose it in rekordbox's list this time.")
            self._choose(got, 0)
            if deck:
                self._keys(pid, 123 if deck == 1 else 124, shift=True)
                self._wait_for(title, deck, wait)
        finally:
            try:
                if deck:
                    self._type(box, before)
                    self._keys(pid, 36)
                    if moved and tab is not None and tab < len(icons):
                        A.AXUIElementPerformAction(icons[tab].ref, "AXPress")
            except Exception:
                pass
            self._back(pid, me)

    def load_row(self, row: int, title: str, deck: int | None, wait: float = 9.0) -> None:
        from .browse import visible
        s, box, _ = self._shape()
        if s is None:
            raise ScreenProblem("Show the song list in rekordbox, then try again.")
        before, typed = box.text if box else "", False
        pid, me = self._front()
        try:
            if row not in visible(s):
                if box is None:
                    raise ScreenProblem("Turn the browse knob to that song first.")
                typed = True
                got = self._search(pid, box, title, 1)
                if got is None or got["count"] > 3:
                    raise ScreenProblem("That song could not be found again. Turn the browse knob to it.")
                s, row = got, 0
            self._choose(s, row)
            if deck:
                self._keys(pid, 123 if deck == 1 else 124, shift=True)
                self._wait_for(title, deck, wait)
        finally:
            if typed and deck:
                try:
                    self._type(box, before)
                    self._keys(pid, 36)
                except Exception:
                    pass
            self._back(pid, me)

    def _wait_for(self, title: str, deck: int, wait: float) -> None:
        from difflib import SequenceMatcher
        from .library import fold
        want, end = fold(title), time.monotonic() + wait
        while time.monotonic() < end:
            time.sleep(.2)
            try:
                now = next((d["title"] for d in self.read()["decks"] if d["no"] == deck), "")
            except ScreenProblem:
                continue
            got = fold(now)
            if got and (got == want or len(got) > 11 and want.startswith(got) or len(want) > 6 and SequenceMatcher(None, got[:len(want)], want).ratio() > .85):
                return
        raise ScreenProblem(f"rekordbox did not put it on Deck {deck}. Check that the shortcuts under Preferences, Keyboard are Performance 1.")

    def report(self) -> str:
        """What the window looks like from outside, for fixing problems. It holds song names and no other personal data."""
        import ApplicationServices as A
        t0, lines = time.monotonic(), []
        nodes = self.scan()
        lines.append(f"scan {time.monotonic() - t0:.2f}s {len(nodes)} parts")
        for n in nodes:
            lines.append(f"{n.role}\t{n.x:.0f},{n.y:.0f} {n.w:.0f}x{n.h:.0f}\t{n.value!r}\t{n.title!r}\t{n.lo}\t{n.hi}")
        return "\n".join(lines)
