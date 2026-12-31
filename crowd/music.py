"""What goes with what: keys on the Camelot wheel, tempos, and genre names."""

from __future__ import annotations

import re

GENRES = {  # the crowd's words, and what labels, shops and people call them
    "drum and bass": r"d(?:rum)?\s*(?:and|&|n|'n'|\+)?\s*b(?:ass)?\b|dnb|jungle|neuro(?:funk)?|jump.?up|liquid",
    "dubstep": r"dubstep|riddim|brostep|140\b|deep dub|tearout",
    "hard techno": r"hard ?techno|schranz|hardcore|gabber|industrial techno",
    "hardstyle": r"hard ?style|rawstyle|hard dance",
    "tech house": r"tech.?house",
    "melodic house": r"melodic|progressive house|organic house|deep house|anjuna",
    "afro house": r"afro|amapiano",
    "uk garage": r"garage|ukg|2.?step|speed garage|bassline",
    "techno": r"techno|minimal",
    "trance": r"trance|psy",
    "disco": r"disco|funk|nu.?disco|soul",
    "house": r"house|jackin",
    "trap": r"trap|phonk|jersey|bass music|future bass|twerk|baile",
    "hip hop": r"hip.?hop|rap\b|r&b|rnb|drill|urban",
    "reggaeton": r"reggaeton|latin|dembow|dancehall|cumbia|bachata|salsa",
    "lofi": r"lo.?fi|chill|ambient|downtempo",
    "rock": r"rock|metal|punk|indie|alternative",
    "pop remix": r"pop|remix|mash.?up|edm|electro|dance|big room|top 40",
}
_RX = [(g, re.compile(r"(?<![a-z])(?:" + p + ")", re.I)) for g, p in GENRES.items()]
TYPICAL = {"drum and bass": (165, 180), "dubstep": (135, 150), "hard techno": (142, 165), "hardstyle": (145, 165), "tech house": (122, 132), "melodic house": (116, 126), "afro house": (110, 125),
           "uk garage": (128, 140), "techno": (128, 145), "trance": (130, 145), "disco": (108, 126), "house": (118, 130), "trap": (130, 170), "hip hop": (75, 110), "reggaeton": (85, 105), "lofi": (65, 95), "rock": (90, 160), "pop remix": (100, 130)}
NEAR = [{"house", "tech house", "disco", "melodic house", "afro house", "pop remix"}, {"techno", "hard techno", "tech house", "trance"}, {"dubstep", "trap", "drum and bass", "hip hop"},
        {"hardstyle", "hard techno", "trance"}, {"uk garage", "house", "drum and bass"}, {"hip hop", "reggaeton", "trap", "pop remix"}, {"lofi", "melodic house", "hip hop"}, {"rock", "pop remix"}]


def genre(*texts: str) -> str:
    for t in texts:
        for g, rx in _RX:
            if t and rx.search(t):
                return g
    return ""


def closeness(a: str, b: str) -> float:
    if not a or not b:
        return .5
    return 1.0 if a == b else .6 if any(a in n and b in n for n in NEAR) else .15


def key(text: str) -> tuple[int, str] | None:
    t = str(text or "").strip()
    m = re.fullmatch(r"(1[0-2]|0?[1-9])\s*([ABab])", t)
    if m:
        return int(m[1]), m[2].upper()
    m = re.fullmatch(r"([A-Ga-g])\s*([#b♯♭]?)\s*(m|min|minor|maj|major|M)?", t)
    if not m:
        return None
    semi = ({"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[m[1].upper()] + {"#": 1, "♯": 1, "b": -1, "♭": -1, "": 0}[m[2]]) % 12
    minor = (m[3] or "") in ("m", "min", "minor")
    major = semi if not minor else (semi + 3) % 12
    return (major * 7 + 7) % 12 + 1, "A" if minor else "B"


def key_match(a, b) -> tuple[float, str]:
    a, b = key(a) if isinstance(a, str) else a, key(b) if isinstance(b, str) else b
    if not a or not b:
        return .5, ""
    step = (b[0] - a[0]) % 12
    if a == b:
        return 1.0, "same key"
    if step == 0:
        return .92, "same key, other mood"
    if a[1] == b[1] and step in (1, 11):
        return .92, "next key on the wheel"
    if a[1] == b[1] and step in (2, 7):
        return .72, "lifts the energy"
    if step in (1, 11):
        return .6, "close key"
    return .2, "keys clash"


def tempo_match(a: float, b: float) -> tuple[float, float]:
    if not a or not b:
        return .5, 0.0
    off = min(((a / (b * k) - 1) * 100 for k in (1, 2, .5)), key=abs)
    d = abs(off)
    return (1.0 if d <= 2 else max(0.0, 1 - (d - 2) / 8)), round(off, 1)
