"""Listens to the DDJ-FLX4's own MIDI, next to rekordbox. It never sends the controller anything."""

from __future__ import annotations

import ctypes as C
import threading
import time


class Hands:
    KNOB = {0x13: "fader", 0x04: "trim", 0x07: "high", 0x0B: "mid", 0x0F: "low", 0x00: "tempo"}
    NOTE = {0x0B: "play", 0x0C: "cue", 0x54: "listen"}

    def __init__(self):
        self.deck = {1: {}, 2: {}}
        self.cross: float | None = None
        self.moved: dict[tuple[int, str], tuple[float, float]] = {}  # (deck, control) -> value and when
        self.moves: list[dict] = []
        self.last = 0.0
        self._scratch = {1: 0.0, 2: 0.0}
        self._browse = 0.0
        self.felt = lambda: None  # called for every message, so nobody has to keep looking

    def message(self, status: int, a: int, b: int, now: float | None = None) -> None:
        now = time.monotonic() if now is None else now
        self.last = now
        kind, ch = status & 0xF0, status & 0x0F
        if kind == 0xB0 and ch in (0, 1):
            d = ch + 1
            if a in self.KNOB:
                self.deck[d][self.KNOB[a]] = b / 127
                self.moved[d, self.KNOB[a]] = (b / 127, now)
            elif a == 0x22 and abs(b - 0x40) > 6:  # the top of the jog wheel, moved quickly
                if now - self._scratch[d] > .8:
                    self._add("scratch", d, now)
                self._scratch[d] = now
        elif kind == 0xB0 and ch == 6 and a == 0x1F:
            self.cross = b / 127
            self.moved[0, "cross"] = (b / 127, now)
        elif kind == 0xB0 and ch == 6 and a in (0x40, 0x64) and b:  # the browse knob
            if now - self._browse > .4:
                self._add("browse", 0, now)
            self._browse = now
        elif kind == 0x90 and b:
            if ch in (0, 1) and a in self.NOTE:
                self._add(self.NOTE[a], ch + 1, now)
            elif ch == 6 and a in (0x46, 0x47):
                self._add("load", a - 0x45, now)
            elif ch in (4, 5) and a == 0x47:
                self._add("effect", 0, now)
            elif ch in (7, 9):
                self._add("pad", 1 if ch == 7 else 2, now)
        self.felt()

    def _add(self, what: str, deck: int, now: float) -> None:
        self.moves = (self.moves + [{"what": what, "deck": deck, "t": now}])[-40:]


def split(data: bytes, running: int = 0) -> tuple[list[tuple[int, int, int]], int]:
    out, i, long = [], 0, False
    while i < len(data):
        x = data[i]
        if x >= 0xF8:
            i += 1
        elif x == 0xF0:
            long, i = True, i + 1
        elif x >= 0xF0:
            long, running, i = False, 0, i + 1
        elif long:
            long = x < 0x80
            i += long
        elif x >= 0x80:
            running, i = x, i + 1
        elif running:
            n = 1 if running & 0xF0 in (0xC0, 0xD0) else 2
            if i + n > len(data):
                break
            if n == 2 and data[i + 1] < 0x80:
                out.append((running, data[i], data[i + 1]))
            i += n
        else:
            i += 1
    return out, running


class Controller:
    """CoreMIDI, used directly. Several apps can listen to one controller, so rekordbox is not disturbed."""

    def __init__(self, hands: Hands, name: str = "FLX4"):
        self.hands, self.want, self.connected, self.problem = hands, name, "", ""
        self._refs, self._lock = [], threading.Lock()
        self._client = C.c_uint32(0)
        self._port = C.c_uint32(0)
        self._sources: set[int] = set()

    def _open(self):
        m = C.CDLL("/System/Library/Frameworks/CoreMIDI.framework/CoreMIDI")
        cf = C.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
        cf.CFStringCreateWithCString.restype = C.c_void_p
        cf.CFStringCreateWithCString.argtypes = [C.c_void_p, C.c_char_p, C.c_uint32]
        cf.CFStringGetCString.argtypes = [C.c_void_p, C.c_char_p, C.c_long, C.c_uint32]
        text = lambda s: cf.CFStringCreateWithCString(None, s.encode(), 0x08000100)
        READ = C.CFUNCTYPE(None, C.c_void_p, C.c_void_p, C.c_void_p)

        def on(packets, _a, _b):
            try:
                n = C.cast(packets, C.POINTER(C.c_uint32))[0]
                at = packets + 4
                for _ in range(min(n, 200)):
                    size = C.c_uint16.from_address(at + 8).value
                    data = C.string_at(at + 10, size)
                    got, self._running = split(data, getattr(self, "_running", 0))
                    for g in got:
                        self.hands.message(*g)
                    at = (at + 10 + size + 3) & ~3
            except Exception:
                pass  # a callback must never raise into macOS
        self._cb = READ(on)
        m.MIDIClientCreate.argtypes = [C.c_void_p, C.c_void_p, C.c_void_p, C.POINTER(C.c_uint32)]
        m.MIDIInputPortCreate.argtypes = [C.c_uint32, C.c_void_p, READ, C.c_void_p, C.POINTER(C.c_uint32)]
        m.MIDIGetSource.argtypes, m.MIDIGetSource.restype = [C.c_ulong], C.c_uint32
        m.MIDIGetNumberOfSources.restype = C.c_ulong
        m.MIDIPortConnectSource.argtypes = [C.c_uint32, C.c_uint32, C.c_void_p]
        m.MIDIObjectGetStringProperty.argtypes = [C.c_uint32, C.c_void_p, C.POINTER(C.c_void_p)]
        if m.MIDIClientCreate(text("Pixel Crowd"), None, None, C.byref(self._client)) or m.MIDIInputPortCreate(self._client, text("Listen"), self._cb, None, C.byref(self._port)):
            raise OSError("macOS did not open MIDI.")
        name = C.c_void_p.in_dll(m, "kMIDIPropertyDisplayName")

        def called(src):
            s = C.c_void_p()
            if m.MIDIObjectGetStringProperty(src, name, C.byref(s)) or not s:
                return ""
            buf = C.create_string_buffer(256)
            cf.CFStringGetCString(s, buf, 256, 0x08000100)
            return buf.value.decode("utf-8", "replace")
        self._m, self._called = m, called

    def look(self) -> str:
        with self._lock:
            try:
                if not hasattr(self, "_m"):
                    self._open()
                here = {}
                for i in range(self._m.MIDIGetNumberOfSources()):
                    src = self._m.MIDIGetSource(i)
                    n = self._called(src)
                    if self.want.lower() in n.lower() or "ddj" in n.lower():
                        here[src] = n
                for src in here:
                    if src not in self._sources and self._m.MIDIPortConnectSource(self._port, src, None) == 0:
                        self._sources.add(src)
                self._sources &= set(here)
                self.connected = next(iter(here.values()), "")
            except Exception as exc:
                self.problem = str(exc)
            return self.connected
