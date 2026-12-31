"""Puts the party in a real city: its time of day and its weather, from Open-Meteo, which needs no account."""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo


class PlaceProblem(Exception):
    pass


def _get(url: str) -> dict:
    try:
        with urllib.request.urlopen(url, timeout=12) as r:
            return json.loads(r.read().decode())
    except (OSError, ValueError) as exc:
        raise PlaceProblem("The weather could not be fetched. Check your internet connection.") from exc


def find(text: str, get=_get) -> list[dict]:
    text = " ".join(str(text).split())[:80]
    if len(text) < 2:
        raise PlaceProblem("Type a city.")
    name, _, hint = text.partition(",")
    got = get("https://geocoding-api.open-meteo.com/v1/search?" + urllib.parse.urlencode({"name": name.strip(), "count": 10, "language": "en"})).get("results") or []
    out = [{"name": r["name"], "region": ", ".join(x for x in (r.get("admin1"), r.get("country")) if x and x != r["name"]), "lat": r["latitude"], "lon": r["longitude"], "zone": r.get("timezone") or "UTC"} for r in got]
    if hint.strip():
        out.sort(key=lambda r: hint.strip().lower() not in r["region"].lower())
    if not out:
        raise PlaceProblem("No city by that name was found.")
    return out[:5]


class Sky:
    def __init__(self, get=_get):
        self._get, self.city, self.now, self._at = get, None, {}, 0.0

    def set(self, city: dict | None) -> None:
        self.city, self.now, self._at = city, {}, 0.0

    def fresh(self) -> None:
        if not self.city or time.monotonic() - self._at < 900 and self.now:
            return
        c = self.city
        got = self._get("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode({"latitude": round(c["lat"], 2), "longitude": round(c["lon"], 2), "current": "temperature_2m,precipitation,weather_code,cloud_cover,is_day", "daily": "sunrise,sunset", "timezone": c["zone"], "forecast_days": 1}))
        cur, day = got.get("current") or {}, got.get("daily") or {}
        code = int(cur.get("weather_code") or 0)
        clock = lambda k, d: (lambda t: int(t[11:13]) + int(t[14:16]) / 60)((day.get(k) or [d])[0] or d)
        self.now = {"temp": cur.get("temperature_2m"), "rain": 1.0 if code in (65, 67, 82, 95, 96, 99) else .6 if code in (53, 55, 61, 63, 66, 80, 81) else .3 if code == 51 else 0.0, "snow": 1.0 if code in (75, 86) else .6 if code in (71, 73, 77, 85) else 0.0,
                    "cloud": (cur.get("cloud_cover") or 0) / 100, "up": clock("sunrise", "2000-01-01T06:30"), "down": clock("sunset", "2000-01-01T18:30")}
        self._at = time.monotonic()

    def snapshot(self, at: datetime | None = None) -> dict:
        try:
            zone = ZoneInfo(self.city["zone"]) if self.city else None
        except Exception:
            zone = None
        t = (at or datetime.now(timezone.utc)).astimezone(zone)
        return {"city": self.city["name"] if self.city else "", "region": self.city["region"] if self.city else "", "hour": round(t.hour + t.minute / 60, 2), "clock": t.strftime("%-I:%M %p"),
                "rain": 0.0, "snow": 0.0, "cloud": 0.0, "up": 6.5, "down": 18.5, "temp": None, **self.now}
