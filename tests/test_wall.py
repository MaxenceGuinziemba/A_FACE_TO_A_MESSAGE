import json
import shutil
import struct
import subprocess
from pathlib import Path

import pytest

from src.tts.engine import VOICES
from src.tts.text_prep import tokenize
from src.wall.build import describe
from src.wall.select import choose, rejection_reason

ROOT = Path(__file__).resolve().parents[1]
GOOD = ("Je veux aider des personnes qui ont tout quitté, parce que je serais heureuse "
        "qu'on fasse la même chose pour moi et pour mes enfants.")


def test_a_plain_testimony_is_accepted():
    assert rejection_reason(GOOD) is None


@pytest.mark.parametrize("extra", [
    "Je m'appelle Claire.", "Écrivez à claire@exemple.fr.", "Mon numéro : 06 12 34 56 78.",
    "J'habite à la montagne.", "Venez au 12 rue des Lilas.", "Avec mon ami Bernard, nous sommes prêts.",
    "J'ai une maladie chronique.", "Je suis un militant socialiste.", "Mon fils a 9 ans.",
    "Je suis d'origine étrangère.", "Je préfère une petite fille.",
])
def test_personal_or_sensitive_details_are_rejected(extra):
    assert rejection_reason(f"{GOOD} {extra}") is not None


def test_selection_covers_dimensions_without_duplicates():
    rows = [{"id": f"{d}{i}", "texte": f"texte {d} numéro {i}", "dimension": d, "genre_voix": g, "score": .5}
            for d in ("espoir", "chaleur", "tristesse") for i, g in enumerate(("female", "male", "unknown"))]
    chosen = choose(rows + rows, 6)
    assert len({r["id"] for r in chosen}) == 6
    assert {r["dimension"] for r in chosen} == {"espoir", "chaleur", "tristesse"}


def test_message_keeps_the_original_words():
    text = "J'ai de l'espoir. Pr eux !"
    words = [("J'ai", .1, .3), ("de", .3, .4), ("l'espoir", .4, .9), ("Pour", 1.2, 1.4), ("eux", 1.4, 1.7)]
    message = describe({"id": "x", "texte": text}, tokenize(text), VOICES["Denise"], words, "audio/x.mp3")
    assert " ".join(w[0] for w in message["words"]) == text
    assert message["emotions"][0][1]["espoir"] > 0 and message["emotions"][1][0] == 1.2
    assert message["duration"] == 1.7
    json.dumps(message)


def test_sculpture_file_is_consistent():
    raw = (ROOT / "wall/assets/bust.bin").read_bytes()
    size = struct.unpack_from("<I", raw)[0]
    header = json.loads(raw[4:4 + size])
    names = {m["name"] for m in header["head"]["morphs"]}
    assert {"jawOpen", "eyeBlinkLeft", "viseme_PP", "viseme_aa", "id_age", "id_crop"} <= names
    assert set(header["hair"]) == {"meche", "boucles", "rond", "carre", "chignon", "haut"}
    vertices = header["head"]["position"]["length"] / 3
    assert vertices < 65536 and header["head"]["attributes"]["scalp"]["length"] == vertices


def test_eyes_stay_aligned_for_every_trait():
    raw = (ROOT / "wall/assets/bust.bin").read_bytes()
    header = json.loads(raw[4:4 + struct.unpack_from("<I", raw)[0]])
    for name, (left, right) in header["eyeFields"].items():
        assert left[0] == pytest.approx(-right[0], abs=3e-4), name
        assert left[1:] == pytest.approx(right[1:], abs=3e-4), name


def test_adding_testimonies_keeps_the_reviews(tmp_path, monkeypatch):
    import pandas as pd

    import src.wall.select as module

    corpus = tmp_path / "corpus.parquet"
    pd.DataFrame({"id": [f"T_{i}" for i in range(6)],
                  "testimony": [f"{GOOD} Voilà mon espoir numéro {n}." for n in "abcdef"]}).to_parquet(corpus)
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(module, "CORPUS", corpus)
    monkeypatch.setattr(module, "SELECTION", tmp_path / "selection.csv")
    # Les textes ne diffèrent qu'à la fin : on neutralise la détection de doublons.
    monkeypatch.setattr(module, "choose", lambda rows, count, seed: rows[:count])
    module.select(count=2)
    path = tmp_path / "selection.csv"
    path.write_text(path.read_text(encoding="utf-8").replace("a relire", "non", 1), encoding="utf-8")
    before = path.read_text(encoding="utf-8")
    module.select(add=2)
    after = path.read_text(encoding="utf-8")
    assert after.startswith(before) and len(after.splitlines()) == 5
    with pytest.raises(SystemExit):
        module.select(count=2)


@pytest.mark.skipif(not shutil.which("node"), reason="Node.js absent")
def test_browser_modules():
    run = subprocess.run(["node", "--test", "tests/wall.test.mjs"], cwd=ROOT, capture_output=True, text=True)
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-1000:]
