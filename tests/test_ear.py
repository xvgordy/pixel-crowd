"""The crowd's ears, tried on music whose beat and drops are known."""
import numpy as np
import pytest

from crowd import synth
from crowd.ear import Ear


def play(x, rate=44100, gain=1.0, hint=0.0):
    e = Ear(rate)
    e.hint = hint
    got, step = [], rate // 20
    for i in range(0, len(x), step):
        e.feed(x[i:i + step] * gain)
        got.append((e.t, e.section, e.bpm, e.phase, e.energy))
    return e, got


@pytest.mark.parametrize("bpm", [90, 100, 124, 128, 140, 150, 174])
def test_finds_the_tempo(bpm):
    x = synth.section("groove", bpm, 12)
    e, _ = play(x)
    assert min(abs(e.bpm - bpm * k) for k in (1, .5, 2)) < bpm * .012, e.bpm


@pytest.mark.parametrize("bpm", [90, 140, 174])
def test_the_tempo_rekordbox_shows_settles_half_or_double(bpm):
    e, _ = play(synth.section("groove", bpm, 12), hint=bpm)
    assert abs(e.bpm - bpm) < bpm * .012


def test_the_beat_lands_on_the_kick():
    bpm = 126
    x = synth.section("groove", bpm, 16)
    _, got = play(x)
    late = [(t % (60 / bpm)) / (60 / bpm) - ph for t, _, _, ph, _ in got if t > 15]
    late = np.array([(d + .5) % 1 - .5 for d in late])
    assert abs(np.median(late)) < .13 and late.std() < .09


@pytest.mark.parametrize("gain", [1.0, .1, .02])
@pytest.mark.parametrize("bpm", [124, 140, 174])
def test_hears_the_drop_once_and_on_time(bpm, gain):
    x = synth.song(bpm)
    e, got = play(x, gain=gain)
    bar = 4 * 60 / bpm
    at = 20 * bar
    drops = [v for v in e.events if v["kind"] == "drop"]
    assert len(drops) == 1 and abs(drops[0]["t"] - at) < 1.2, (drops, at)
    before = {s for t, s, *_ in got if at - 3 * bar < t < at - .3}
    assert before & {"build", "breakdown"}, before


def test_a_steady_groove_has_no_drops():
    e, _ = play(synth.section("groove", 128, 40))
    assert not [v for v in e.events if v["kind"] == "drop"]


def test_silence_and_the_music_coming_back():
    x = np.concatenate([synth.section("groove", 128, 6), np.zeros(44100 * 4, np.float32), synth.section("groove", 128, 4)])
    e, _ = play(x)
    assert [v["kind"] for v in e.events if v["kind"] in ("silence", "music")] == ["music", "silence", "music"]


def test_nothing_at_all_is_just_silence():
    e, _ = play(np.zeros(44100 * 5, np.float32))
    assert e.section == "silence" and not e.events and e.energy == 0


@pytest.mark.parametrize("rate", [22050, 44100, 48000, 96000])
def test_any_sound_card(rate):
    x = synth.section("groove", 128, 10)
    y = np.interp(np.arange(0, len(x) - 1, 44100 / rate), np.arange(len(x)), x).astype(np.float32)
    e = Ear(rate)
    for i in range(0, len(y), 1000):
        e.feed(np.stack([y[i:i + 1000]] * 2, axis=1))
    assert abs(e.bpm - 128) < 2
