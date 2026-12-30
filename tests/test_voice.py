import subprocess
import sys

import pytest

from src.tts.engine import VOICES, align, prosody, select_voice
from src.tts.text_prep import detect_speaker_gender, spoken_text, tokenize
from src.tts.visemes import number_words, viseme_track, word_sounds


def speak(text):
    return spoken_text(tokenize(text))


def test_displayed_words_are_never_rewritten():
    text = "tweeter,retweeter, signer des péritions... pr eux !"
    assert " ".join(t.display for t in tokenize(text)) == text


def test_unknown_words_are_not_replaced_by_a_guess():
    # L'ancien correcteur disait « tenter, retenter ».
    assert "tweeter" in speak("tweeter, retweeter") and "tenter" not in speak("tweeter, retweeter")


@pytest.mark.parametrize("written, spoken", [
    ("bcp d'espoir pr eux", "beaucoup d'espoir pour eux."),
    ("j ai une idée", "j'ai une idée."),
    ("dont j.admire le courage", "dont j'admire le courage."),
    ("l'acceuil des autres", "l'accueil des autres."),
    ("ACCUEILLIR !!!", "Accueillir!"),
    ("Merci 🙏", "Merci."),
])
def test_pronunciation(written, spoken):
    assert speak(written) == spoken


@pytest.mark.parametrize("text, gender", [
    ("Je suis terriblement peinée par tout cela.", "female"),   # « terriblement » donnait un homme
    ("Je me sens très concernée.", "female"), ("Je suis consterné.", "male"),
    ("Ma femme et moi voulons aider.", "male"), ("Mon mari est d'accord.", "female"),
    ("Nous sommes prêts.", "unknown"), ("", "unknown"),
])
def test_first_person_agreement(text, gender):
    assert detect_speaker_gender(text) == gender


def test_voice_is_stable_across_python_processes():
    code = "from src.tts.engine import select_voice; print([select_voice(f'F2_{i}', 'espoir').name for i in range(12)])"
    runs = {subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout for _ in range(2)}
    assert len(runs) == 1 and "Vivienne" in (out := runs.pop()) and "Remy" in out


def test_voice_matches_known_gender():
    for dimension in ("tristesse", "espoir"):
        for gender in ("female", "male"):
            assert select_voice("x", dimension, gender).gender == gender
    assert len(VOICES) == 4


def test_prosody_never_exceeds_the_safe_range():
    assert prosody({"voice_speed": 9, "voice_pitch": 9, "voice_energy": 9}) == {
        "rate": "+15%", "pitch": "+10Hz", "volume": "+15%"}


def test_every_word_gets_its_moment():
    tokens = tokenize("J'ai bcp d'espoir , pour eux")
    words = [("J'ai", .1, .3), ("beaucoup", .3, .7), ("d'espoir", .7, 1.2), ("pour", 1.4, 1.6), ("eux", 1.6, 1.9)]
    spans = align(tokens, words)
    assert [t.display for t in tokens] == ["J'ai", "bcp", "d'espoir", ",", "pour", "eux"]
    assert spans == [(.1, .3), (.3, .7), (.7, 1.2), (1.2, 1.2), (1.4, 1.6), (1.6, 1.9)]


def test_alignment_survives_a_missing_word():
    spans = align(tokenize("un deux trois"), [("un", 0, .2), ("trois", .5, .8)])
    assert spans[0] == (0, .2) and spans[2] == (.5, .8)


@pytest.mark.parametrize("word, sounds", [
    ("bonjour", ["PP", "ON", "CH", "U", "RR"]), ("maison", ["PP", "E", "SS", "ON"]),
    ("temps", ["DD", "AN"]), ("peuvent", ["PP", "EU", "FF"]), ("famille", ["FF", "aa", "PP", "I", "I"]),
    ("beaucoup", ["PP", "O", "kk", "U"]),
])
def test_french_sounds(word, sounds):
    assert word_sounds(word) == sounds


def test_numbers():
    assert [number_words(n) for n in (0, 17, 25, 75, 98, 200, 2015)] == [
        "zéro", "dix-sept", "vingt cinq", "soixante quinze", "quatre-vingt dix-huit", "deux cent", "deux mille quinze"]


def test_viseme_track_is_ordered_and_stays_inside_words():
    track = viseme_track([("bonjour", 0.0, .5), ("à", .5, .6), ("vous", .8, 1.1)])
    assert all(a[1] <= b[0] + 1e-6 for a, b in zip(track, track[1:]))
    assert track[0][0] == 0 and track[-1][1] == pytest.approx(1.1)
    assert not any(start < .7 < end for start, end, _ in track)   # bouche au repos dans le silence
