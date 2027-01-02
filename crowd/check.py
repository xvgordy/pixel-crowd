"""`Pixel Crowd --check` prints whether every part of the app works on this Mac. It asks for nothing and changes nothing."""

from __future__ import annotations

import sys


def main() -> int:
    from .api import VERSION
    print("Pixel Crowd", VERSION, "Python", sys.version.split()[0])
    bad = 0

    def part(name, fn):
        nonlocal bad
        try:
            print(f"{name}: {fn()}")
        except Exception as exc:
            bad += 1
            print(f"{name}: FAILED {type(exc).__name__}: {exc}")

    def library():
        from .library import Library
        x = Library()
        x.load()
        if x.problem:
            raise RuntimeError(x.problem)
        s = next((s for s in x.songs if s["wave"]), None)
        w = x.wave(s["id"]) if s else {"h": []}
        d = x.detail(s["id"]) if s else {"low": "", "beats": [], "parts": []}
        mean = lambda k: round(sum(ord(c) - 48 for c in d[k]) / max(1, len(d[k])), 1) if d["low"] else 0
        print(f"Big waveform: {len(d['low'])} steps, low {mean('low')} mid {mean('mid')} high {mean('high')}, {len(d['beats'])} beats, {len(d['parts'])} parts, {sum(1 for q in x.songs if q['wave'])} songs have one")
        return f"{len(x.songs)} songs, {len(x.lists)} playlists, {sum(1 for s in x.songs if s['genre'])} with a genre, {sum(1 for s in x.songs if s['key'])} with a key, waveform {len(w['h'])} points"

    def follows():
        from .library import Library
        from .score import Score
        x = Library()
        x.load()
        some = [s for s in x.songs if s["wave"]]
        some = some[::max(1, len(some) // 160)][:160]
        n = with_ = drops = near = chorus = met = grid = 0
        for s in some:
            d = x.detail(s["id"])
            if not d["low"]:
                continue
            q = Score(d)
            n, with_, drops, grid = n + 1, with_ + bool(q.drops), drops + len(q.drops), grid + bool(q.ones)
            c = [a for a, k in q.parts if k == "Chorus"]
            near += sum(any(abs(a - b) < q.beat * 2 for b in c) for a, _ in q.drops)
            chorus, met = chorus + len(c), met + sum(any(abs(a - b) < q.beat * 2 for a, _ in q.drops) for b in c)
        return f"{n} songs looked at, {grid} with a grid, {with_} with a drop, {drops / max(1, n):.1f} drops each, {near / max(1, drops):.0%} of them where a chorus starts, {met / max(1, chorus):.0%} of choruses come with one"

    def sound():
        import catap
        from .screen import APP
        d = catap.list_audio_devices()
        r = [p for p in catap.list_audio_processes() if p.bundle_id == APP]
        return f"{len(d)} devices, DDJ {[(x.name, [s.num_channels for s in x.output_streams]) for x in d if 'ddj' in x.name.lower()]}, rekordbox has sound: {bool(r)}"

    def midi():
        from .flx4 import Controller, Hands
        c = Controller(Hands())
        c.look()
        if c.problem:
            raise RuntimeError(c.problem)
        return c.connected or "no controller plugged in"

    def screen():
        from .screen import Rekordbox
        return f"rekordbox open: {Rekordbox.app() is not None}, permission: {Rekordbox.allowed()}"

    def ears():
        from . import synth
        from .ear import Ear
        e = Ear()
        e.feed(synth.song(126))
        return f"{e.bpm:.0f} BPM, {[v['kind'] for v in e.events]}"

    def online():
        import ssl
        import urllib.request
        return f"certificates {ssl.create_default_context().cert_store_stats()['x509_ca']}, NVIDIA {urllib.request.urlopen('https://integrate.api.nvidia.com/v1/models', timeout=20).status}"
    def crowd_ai():
        import time
        from .brain import Brain
        from .foresight import Foresight
        from .secrets import KeychainSecrets
        k = KeychainSecrets()
        if not k.is_set("nvidia_key"):
            return "no key saved"
        b = Brain(lambda: k.get("nvidia_key"))
        f, t, s = Foresight(None, b.say), time.monotonic(), {"title": "One More Time", "artist": "Daft Punk"}
        f.want(s, {"bpm": 123})
        f.work(t)
        got = f.of(s)
        if not got:
            raise RuntimeError(b.problem or "no usable answer")
        return f"{b.used} in {time.monotonic() - t:.1f} s: {got['move']}, sign {got['sign']!r}, {sum(len(x) for x in got['lines'].values())} lines"
    for n, f in (("Library", library), ("Drops", follows), ("Sound", sound), ("Controller", midi), ("Window", screen), ("Ears", ears), ("Internet", online), ("AI", crowd_ai)):
        part(n, f)
    print("CHECK-OK" if not bad else f"CHECK-BAD {bad}")
    return 1 if bad else 0
