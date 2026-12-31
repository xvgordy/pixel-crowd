"""Reading rekordbox's window, from the positions its real window showed on 30 December 2026 (rekordbox 7, Performance mode)."""
from crowd import screen
from crowd.flx4 import Hands, split
from crowd.screen import Node


def window(one=("PARADISE", "KID BABYLON", "138.00", "1A", "-03:17", ".7", "00:02", ".2"), two=("Not Loaded.", "", "", "", "-00:00", ".0", "00:00", ".0"), dy=0, wide=0):
    t = lambda x, y, w, h, v="": Node("AXStaticText", x, y + dy, w, h, v)
    s = lambda x, y, w, h, v, lo=0.0, hi=1.0: Node("AXSlider", x, y + dy, w, h, v, "", lo, hi)
    out = [t(1404, 36, 38, 12, "9:57"), t(251, 92, 38, 11, "L/D"), t(287, 105, 64, 16, "3/4"), t(479, 560, 17, 10), t(8, 280, 12, 12, "1"), t(791 + wide, 280, 12, 12, "2"), t(478, 391, 40, 18, "MUTE"),
           t(268, 592, 330, 14, "Collection (2173 Tracks)")]
    for x, d in ((63, one), (847 + wide, two)):
        out += [t(x, 282, 425, 18, d[0]), t(x, 303, 99, 14, d[1]), t(x + 114, 303, 44, 14, d[2]), t(x + 163, 303, 40, 14, d[3]), t(x + 309, 301, 46, 16, d[4]), t(x + 355, 301, 12, 16, d[5]), t(x + 367, 301, 43, 16, d[6]), t(x + 409, 301, 12, 16, d[7])]
    for x, f in ((690, 1.0), (742, .25)):
        out += [s(x, y, 24, 24, .5) for y in (288, 321, 354, 386)] + [s(x, 447, 24, 55, f)]
    out += [s(1153, 31, 22, 22, .8), s(258, 103, 24, 20, .5), s(680, 554, 95, 24, .5), s(454, 553, 24, 24, .5), Node("AXTextArea", 1238, 590 + dy, 150, 18, "")]
    return out


def test_finds_the_parts():
    f = screen.layout(window())
    assert [d["no"] for d in f["decks"]] == [1, 2] and f["cross"].w == 95 and set(f["mixer"]) == {1, 2} and set(f["mixer"][1]) == {"fader", "trim", "high", "mid", "low"}
    assert f["search"].role == "AXTextArea" and f["count"].text.startswith("Collection")


def test_reads_the_decks():
    a, b = screen.decks(screen.layout(window()))
    assert (a["title"], a["artist"], a["bpm"], a["key"], a["left"], a["gone"]) == ("PARADISE", "KID BABYLON", 138.0, "1A", 197.7, 2.2)
    assert a["fader"] == 1.0 and b["fader"] == .25 and not b["loaded"] and b["title"] == "" and b["gone"] is None


def test_a_moved_or_wider_window_still_reads():
    a, b = screen.decks(screen.layout(window(two=("Take You To Paradise", "Scott Steer", "128.00", "5A", "-02:33", ".7", "00:00", ".0"), dy=60, wide=200)))
    assert a["title"] == "PARADISE" and b["title"] == "Take You To Paradise" and b["key"] == "5A"


def test_levels_in_any_scale():
    assert Node("AXSlider", 0, 0, 1, 1, 64, "", 0, 128).level() == .5 and Node("AXSlider", 0, 0, 1, 1, "50 %").level() == .5 and Node("AXSlider", 0, 0, 1, 1, 0, "", -1, 1).level() == .5
    assert Node("AXSlider", 0, 0, 1, 1, None).level() is None


def test_an_empty_window_is_no_error():
    f = screen.layout([])
    assert f["decks"] == [] and f["search"] is None


def test_the_controller():
    h = Hands()
    for m in split(bytes([0x90, 0x0B, 0x7F, 0x90, 0x0B, 0x00, 0xB1, 0x13, 0x40, 0x33, 0x10, 0xB6, 0x1F, 0x7F, 0xF0, 1, 2, 3, 0xF7, 0x96, 0x47, 0x7F, 0xF8, 0xB0, 0x22, 0x60]))[0]:
        h.message(*m, now=1.0)
    assert [(m["what"], m["deck"]) for m in h.moves] == [("play", 1), ("load", 2), ("scratch", 1)] and round(h.deck[2]["fader"], 2) == .5 and h.cross == 1.0


def test_broken_midi_is_harmless():
    assert split(b"\x40\x40\x90")[0] == [] and split(b"\x90\x0b")[0] == []


def test_a_soundcloud_song_at_another_speed():
    """Its logo pushes the title to the right, and the speed it really plays at stands in the wheel. No scale is given for the faders."""
    w = window(two=("Take You To Paradise", "Scott Steer", "128.00", "5A", "-02:33", ".7", "00:00", ".0"))
    for n in w:
        if n.text in ("PARADISE", "Take You To Paradise"):
            n.x, n.w = n.x + 23, n.w - 19
        if n.role == "AXSlider":
            n.lo = n.hi = None
            n.value = "-10.0000000" if n.w == 95 else "100" if n.h == 55 else "0.0"
    w += [Node("AXTextArea", 541, 456, 54, 23, " 128.00"), Node("AXTextArea", 870, 456, 54, 23, " 126.50")]
    f = screen.layout(w)
    a, b = screen.decks(f)
    assert (a["artist"], a["bpm"], a["own"], a["key"], a["fader"]) == ("KID BABYLON", 128.0, 138.0, "1A", 1.0) and (b["artist"], b["bpm"], b["own"], b["key"]) == ("Scott Steer", 126.5, 128.0, "5A")
    assert f["cross"].level() == 0 and f["search"].w == 150


def test_a_deck_that_follows_beat_sync():
    """While Beat Sync drives a deck, the number in the wheel is plain text with the song's own tempo in small below it. The key button shows the key it sounds in."""
    w = window(two=("Paper Moon", "Kid Lantern", "130.00", "12A", "-02:11", ".6", "00:00", ".3"))
    w += [Node("AXTextArea", 547, 462, 54, 23, " 134.00"), Node("AXStaticText", 879, 462, 54, 23, " 134.00"), Node("AXStaticText", 869, 485, 34, 11, "130.00"), Node("AXButton", 1322, 309, 25, 12, "1A", "1A"), Node("AXButton", 1349, 309, 15, 12, "+1", "+1"), Node("AXButton", 1392, 283, 44, 22, "On", "BEAT\nSYNC")]
    a, b = screen.decks(screen.layout(w))
    assert (b["bpm"], b["own"], b["key"], b["sync"]) == (134.0, 130.0, "1A", True) and a["key"] == "1A" and a["bpm"] == 134.0


def test_what_a_controller_without_a_screen_cannot_show():
    import numpy as np
    from crowd.browse import lamps
    B = lambda x, y, w, h, t, v=None: Node("AXButton", x, y, w, h, v if v is not None else t, t)
    T = lambda x, y, w, h, t: Node("AXStaticText", x, y, w, h, t)
    w = window(two=("Lift Off", "Kid Lantern", "130.00", "12A", "-02:11", ".6", "00:00", ".3"))
    w = [n for n in w if not (n.role == "AXSlider" and n.w == 24 and n.h == 24 and n.x in (690, 742))]
    for x, vals in ((690, ("0.0", "-4.9359375", "0.0000000", "-2.8421875")), (742, ("0.0", "0.0", "0.0", "0.0"))):
        for y, v, t in zip((291, 324, 357, 390), vals, ("TRIM", "VOCAL", "INST", "DRUMS")):
            w += [Node("AXSlider", x, y, 24, 24, v), T(x - 7, y + 20, 38, 10, t)]
    for x0, loop, slip in ((391, "4", "Off"), (1011, "1/16", "On")):
        r = 469 if x0 == 391 else 801
        w += [B(x0, 426, 68, 32, loop), B(r + 170, 426, 30, 18, "SLIP", slip), B(r + 170, 454, 30, 18, "Q"), B(r + 170, 518, 30, 18, "MT"), T(r + 107, 485, 32, 11, "±6"), B(601 if x0 == 391 else 1392, 309, 70, 13, "MASTER")]
    for x in (255, 899):
        w += [B(x, 65, 80, 18, "ECHO"), T(x + 44, 93, 47, 11, "BEAT"), T(x + 35, 106, 65, 16, "3/4"), B(x - 100, 77, 19, 17, "channelSelectButton1"), B(x - 80, 77, 19, 17, "channelSelectButton2"), B(x + 110, 65, 79, 18, "REVERB")]
    f = screen.layout(w)
    a, b = screen.decks(f)
    assert a["gear"] == {"loop": "4", "slip": False, "range": "±6", "knobs": [["VOCAL", -4.9], ["DRUMS", -2.8]]} and b["gear"] == {"loop": "1/16", "slip": True, "range": "±6", "knobs": []}
    assert [(x["name"].title, x["beats"].text) for x in f["fx"]] == [("ECHO", "3/4")] * 2
    img = np.full((841, 1470, 3), 40, np.uint8)
    blue = lambda n: img.__setitem__((slice(int(n.y), int(n.y + n.h)), slice(int(n.x), int(n.x + n.w))), (47, 111, 224))
    for n in (f["decks"][0]["gear"]["loop"], f["decks"][0]["gear"]["quantize"], f["decks"][1]["gear"]["lock"], f["fx"][0]["name"], f["fx"][0]["to"]["1"]):
        blue(n)
    x = lamps(img, 1.0, f)
    assert x["decks"][1]["looping"] and x["decks"][1]["quantize"] and not x["decks"][1]["lock"] and x["decks"][2]["lock"] and not x["decks"][2]["looping"] and x["fx"][0] == {"on": True, "to": ["1"]} and not x["fx"][1]["on"]


def test_buttons_with_only_a_title_do_not_look_like_a_closed_window(monkeypatch):
    """rekordbox gives an effect's name, a loop's length and the current key only as a title. Asking those for a value fails."""
    import sys
    import types

    import pytest
    from crowd.screen import Rekordbox, ScreenProblem
    B = lambda x, y, w, h, t: Node("AXButton", x, y, w, h, t, t)
    T = lambda x, y, w, h, t: Node("AXStaticText", x, y, w, h, t)
    w = window(two=("Lift Off", "Kid Lantern", "130.00", "12A", "-02:11", ".6", "00:00", ".3"))
    w += [B(391, 426, 68, 32, "4"), B(1011, 426, 68, 32, "8"), B(531, 309, 25, 12, "4A"), B(1322, 309, 25, 12, "12A"), Node("AXTextArea", 547, 462, 54, 23, " 134.00"), Node("AXTextArea", 879, 462, 54, 23, " 134.00")]
    for x in (255, 899):
        w += [B(x, 65, 80, 18, "ECHO"), T(x + 44, 93, 47, 11, "BEAT"), T(x + 35, 106, 65, 16, "3/4")]
    for n in w:
        n.ref = n
    dead, bare = set(), {id(n) for n in w if n.role == "AXButton" and n.title == n.value}

    def ask(ref, what, _):
        if id(ref) in dead or what == "AXValue" and id(ref) in bare:
            return -25212, None
        return 0, ref.title if what == "AXTitle" else ref.value
    monkeypatch.setitem(sys.modules, "ApplicationServices", types.SimpleNamespace(AXUIElementCopyAttributeValue=ask))
    rb = Rekordbox()
    monkeypatch.setattr(rb, "scan", lambda: w)
    for _ in range(3):
        a, b = rb.read()["decks"]
    assert (a["gear"]["loop"], b["gear"]["loop"], b["title"], rb.read()["fx"][0]) == ("4", "8", "Lift Off", {"name": "ECHO", "beats": "3/4"})
    next(n for n in w if n.title == "8").title = "16"  # the loop is made longer on the controller
    assert rb.read()["decks"][1]["gear"]["loop"] == "16"
    dead.update(id(n) for n in w)  # and when the window really goes, it says so
    with pytest.raises(ScreenProblem):
        rb.read()


def test_a_redrawn_deck_is_found_again_at_once(monkeypatch):
    """Loading a song makes rekordbox throw some of its parts away. That used to blank both decks for over a second."""
    import sys
    import types

    from crowd.screen import Rekordbox
    now, dead = {"w": window()}, set()
    monkeypatch.setitem(sys.modules, "ApplicationServices", types.SimpleNamespace(AXUIElementCopyAttributeValue=lambda ref, what, _: (-25202, None) if id(ref) in dead else (0, ref.value)))
    rb = Rekordbox()

    def scan():
        for n in now["w"]:
            n.ref = n
        return now["w"]
    monkeypatch.setattr(rb, "scan", scan)
    assert rb.read()["decks"][0]["title"] == "PARADISE"
    dead.update(id(n) for n in now["w"])
    old, now["w"] = now["w"], window(one=("Lift Off", "Kid Lantern", "130.00", "12A", "-02:11", ".6", "00:00", ".3"))
    assert rb.read()["decks"][0]["title"] == "Lift Off" and old
