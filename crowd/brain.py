"""The crowd's opinions. NVIDIA listens to a few seconds of the music and says what it is and what these people would say.

The fast reactions never wait for this: they come from ear.py. Without a key everything else still works.
"""

from __future__ import annotations

import base64
import io
import json
import re
import time
import urllib.error
import urllib.request
import wave

import numpy as np

from .music import GENRES, genre as as_genre

URL = "https://integrate.api.nvidia.com/v1"
EARS = "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning"  # hears sound
WORDS = "nvidia/nemotron-3.5-super-vl-120b-a12b"  # reads and writes
FAMILIES = ("nemotron", "deepseek", "kimi", "qwen", "glm", "gpt-oss", "minimax", "llama", "mistral")
NOT_CHAT = re.compile(r"embed|rerank|guard|safety|reward|retriev|parse|ocr|translat|tts|asr|speech|whisper|riva|clip|detector|coder|diffusion|flux|cosmos|bio|protein|content|topic|pii|calibration|nv-|video|-base$", re.I)


class BrainProblem(Exception):
    def __init__(self, text: str, again: bool = False, code: int = 0):
        super().__init__(text)
        self.again, self.code = again, code


def wav(x: np.ndarray, rate: int = 16000) -> bytes:
    f = io.BytesIO()
    top = max(.05, float(np.abs(x).max()) if len(x) else 1)
    with wave.open(f, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(rate)
        w.writeframes((np.clip(x / top * .9, -1, 1) * 32767).astype("<i2").tobytes())
    return f.getvalue()


def first_json(text: str) -> dict:
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    for m in re.finditer(r"\{", text):
        try:
            got, _ = json.JSONDecoder().raw_decode(text[m.start():])
            if isinstance(got, dict):
                return got
        except ValueError:
            continue
    raise BrainProblem("The AI's answer could not be read.", True)


BAD = re.compile(r"https?:|www\.|[@#<>{}\[\]\\]|\b(?:fuck|shit|bitch|cunt|nigg|fag|slut|whore|rape|kill|cocaine|ketamine|molly|mdma|weed|drugs?|sexy?|naked)\w*", re.I)


def tidy(got: dict, ids: set[str]) -> dict:
    g = as_genre(str(got.get("genre", ""))) or ""
    try:
        energy = max(1, min(10, round(float(got.get("energy", 5)))))
    except (TypeError, ValueError):
        energy = 5
    lines = []
    for x in got.get("lines") or []:
        if not isinstance(x, dict):
            continue
        text = " ".join(str(x.get("text", "")).split()).strip("\"' ")
        who = str(x.get("who", ""))
        if who in ids and 2 <= len(text) <= 60 and not BAD.search(text) and all(l["who"] != who for l in lines):
            lines.append({"who": who, "text": text})
    short = lambda k, n: (lambda t: "" if BAD.search(t) else t)(" ".join(str(got.get(k, "")).split())[:n])
    return {"genre": g, "energy": energy, "mood": short("mood", 40), "sounds": short("sounds", 90), "vocals": bool(got.get("vocals") is True or str(got.get("vocals", "")).lower() in ("yes", "true")), "lines": lines[:4]}


class Brain:
    def __init__(self, key, fetch=None):
        self._key, self._fetch = key, fetch or self._post
        self._busy: dict[str, float] = {}
        self._secs, self._form = 8.0, 0  # how much sound is sent, and how it is wrapped; both adjust to what NVIDIA takes
        self._models: list[str] = []
        self.used, self.problem = "", ""

    def _open(self, path: str, body: dict | None, timeout: float) -> dict:
        key = self._key()
        if not key:
            raise BrainProblem("Paste your NVIDIA key first.")
        req = urllib.request.Request(URL + path, data=json.dumps(body).encode() if body is not None else None, headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as exc:
            c = exc.code
            if c in (401, 403):
                raise BrainProblem("NVIDIA did not accept the key. Check it and paste it again.", code=c) from exc
            if c in (400, 413, 415, 422):
                raise BrainProblem("NVIDIA did not take that request.", True, c) from exc
            raise BrainProblem("NVIDIA is busy. The crowd keeps going without it." if c == 429 or c >= 500 else "That model is not available with your key.", True, c) from exc
        except (OSError, ValueError) as exc:
            raise BrainProblem("NVIDIA could not be reached. Check your internet connection.", True) from exc

    def _post(self, model: str, messages: list, tokens: int, heat: float) -> str:
        extra = {"chat_template_kwargs": {"enable_thinking": False}} if "nemotron-3" in model else {}
        got = self._open("/chat/completions", {**extra, "model": model, "messages": messages, "max_tokens": tokens, "temperature": heat}, 45)
        return (got.get("choices") or [{}])[0].get("message", {}).get("content") or ""

    def models(self) -> list[str]:
        if not self._models:
            self._models = [m["id"] for m in self._open("/models", None, 20).get("data", []) if m.get("id")]
        return self._models

    def test(self) -> str:
        try:
            self._ask(WORDS, [{"role": "user", "content": "Reply with OK"}], 5, 0)
            return ""
        except BrainProblem as exc:
            return "" if exc.code in (429, 500, 502, 503, 504) else str(exc)

    def _ask(self, first: str, messages: list, tokens: int, heat: float) -> str:
        now, last = time.monotonic(), None
        queue = [first]
        tried = 0
        while queue and tried < 5:
            m = queue.pop(0)
            if self._busy.get(m, 0) > now and (queue or tried):
                continue
            tried += 1
            try:
                text = self._fetch(m, messages, tokens, heat)
                self.used, self.problem = m, ""
                return text
            except BrainProblem as exc:
                last = exc
                if not exc.again:
                    raise
                self._busy[m] = time.monotonic() + 300
                if tried == 1:
                    try:
                        size = lambda n: abs(max([float(x) for x in re.findall(r"(\d+(?:\.\d+)?)b(?![a-z])", n.lower())] or [60]) - 100)
                        fam = lambda n: next((i for i, f in enumerate(FAMILIES) if f in n.lower()), 99)
                        queue = sorted((x for x in self.models() if x != first and fam(x) < 99 and not NOT_CHAT.search(x)), key=lambda n: (fam(n), size(n)))
                    except BrainProblem:
                        break
        self.problem = str(last) if last else ""
        raise last or BrainProblem("NVIDIA is busy.", True)

    def say(self, text: str, tokens: int, heat: float) -> str:
        return self._ask(WORDS, [{"role": "user", "content": text}], tokens, heat)

    @property
    def ready(self) -> bool:
        return bool(self._key())

    def listen(self, sound: np.ndarray, room: dict, people: list[dict]) -> dict:
        """Send some seconds of music and get back what it is and what three of these people say about it."""
        who = "\n".join(f"- {p['id']}: {p['about']}. Likes {', '.join(p['likes'][:3])}. Right now {'loving it' if p['feel'] > 65 else 'not into it' if p['feel'] < 35 else 'fairly happy'}." for p in people)
        ask = (f"You are hearing {{s}} seconds of a DJ set at a {room['place'].lower()}. {room['about']}\nListen to it. Then answer with ONE JSON object and nothing else:\n"
               '{"genre": one of [' + ", ".join(GENRES) + '], "energy": 1 to 10, "mood": "two or three words", "vocals": true or false, "sounds": "what stands out in the sound, under 12 words", '
               '"lines": [{"who": id, "text": "what they shout or mutter"}]}\n'
               "Write a line for each of these people, about what you really hear (the vocal, the bass, the melody, the speed). " + ("They are here to dance and love everything; no criticism at all. " if room.get("strict", .4) < .1 else "They are kind but honest. " if room.get("strict", .4) < .6 else "They are hard to please and may be harsh about weak music, in a funny way. ") + "Nobody asks for songs, genres or changes, and nobody mentions musical keys. "
               " Under 45 characters, funny, natural, no swearing, no drugs, nothing sexual, no emoji, no real artist or song names.\n" + who)
        ids = {p["id"] for p in people}
        if self._busy.get(EARS, 0) <= time.monotonic():
            for _ in range(4):
                x = sound[-int(16000 * self._secs):]
                if len(x) < 16000 * 2:
                    raise BrainProblem("Not enough music yet.", True)
                data = base64.b64encode(wav(x)).decode()
                part = {"type": "audio_url", "audio_url": {"url": "data:audio/wav;base64," + data}} if self._form == 0 else {"type": "input_audio", "input_audio": {"data": data, "format": "wav"}}
                try:
                    got = tidy(first_json(self._fetch(EARS, [{"role": "user", "content": [part, {"type": "text", "text": ask.replace("{s}", f"{self._secs:g}")}]}], 500, .4)), ids)
                    self.used, self.problem = EARS, ""
                    return {**got, "heard": True}
                except BrainProblem as exc:
                    if exc.code in (400, 415, 422) and self._form == 0:
                        self._form = 1
                    elif exc.code in (400, 413, 415, 422) and self._secs > 4:
                        self._form, self._secs = 0, 4.0
                    elif not exc.again:
                        raise
                    else:
                        self._busy[EARS] = time.monotonic() + (120 if exc.code else 30)
                        break
        # the hearing model is busy: another one writes the lines from what the Mac measured itself
        text = ask.replace("You are hearing {s} seconds of", "You can not hear it, but this was measured during").replace("Listen to it. Then answer", "Answer")
        got = tidy(first_json(self._ask(WORDS, [{"role": "user", "content": text}], 500, .6)), ids)
        return {**got, "genre": "", "sounds": "", "heard": False}

    def notes(self, recap: dict) -> list[str]:
        songs = [{"n": i + 1, "bpm": s["bpm"], "key": s["key"], "genre": s["genre"], "seconds": s["secs"], "crowd": s["avg"], "change": s["moved"]} for i, s in enumerate(recap["songs"])][:60]
        got = first_json(self._ask(WORDS, [{"role": "user", "content": "A DJ practised a set for a simulated crowd. Mood is 0 to 100. Give 3 specific, useful notes on order, tempo, keys and length, each under 140 characters, naming song numbers. "
                                            "Only use these numbers and do not invent anything. Answer with JSON {\"notes\": [\"...\"]}.\n" + json.dumps({"average": recap["average"], "peak": recap["peak"], "songs": songs})}], 500, .3))
        n = len(songs)
        out = []
        for x in got.get("notes") or []:
            t = " ".join(str(x).split())
            used = [int(a) for a in re.findall(r"(?:song|track|number|#)s?\s*(\d{1,2})\b", t, re.I)]
            if 10 < len(t) <= 220 and not re.search(r"https?:|[<>{}]", t) and all(1 <= a <= n for a in used):
                out.append(t)
        return out[:3]
