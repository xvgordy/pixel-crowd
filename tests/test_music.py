import pytest

from crowd.music import closeness, genre, key, key_match, tempo_match


@pytest.mark.parametrize("text,want", [("Drum & Bass", "drum and bass"), ("DnB", "drum and bass"), ("Tech House", "tech house"), ("Deep House", "melodic house"), ("House", "house"), ("Hip-hop/Rap", "hip hop"),
                                       ("Dubstep", "dubstep"), ("Hard Techno", "hard techno"), ("UKG", "uk garage"), ("Amapiano", "afro house"), ("", ""), ("Podcast", ""), ("Trap", "trap"), ("Techno", "techno")])
def test_genre(text, want):
    assert genre(text) == want


def test_the_title_helps_when_there_is_no_tag():
    assert genre("", "Feelings (DnB Flip)") == "drum and bass"


@pytest.mark.parametrize("text,want", [("8A", (8, "A")), ("11B", (11, "B")), ("Am", (8, "A")), ("C", (8, "B")), ("F#m", (11, "A")), ("Bbm", (3, "A")), ("Db", (3, "B")), ("G", (9, "B")), ("", None), ("H", None)])
def test_key(text, want):
    assert key(text) == want


def test_keys_that_go_together():
    assert key_match("8A", "8A")[0] == 1 and key_match("8A", "9A")[0] > .9 and key_match("12A", "1A")[0] > .9 and key_match("8A", "8B")[0] > .9
    assert key_match("8A", "2A")[0] < .3 and key_match("8A", "")[0] == .5


def test_tempos():
    assert tempo_match(128, 128) == (1.0, 0) and tempo_match(174, 87)[0] == 1 and tempo_match(128, 174)[0] == 0
    assert tempo_match(128, 124)[1] == 3.2


def test_near_genres():
    assert closeness("house", "house") == 1 > closeness("house", "tech house") > closeness("house", "dubstep")
