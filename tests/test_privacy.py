"""Le dépôt est public : aucun témoignage ne doit se trouver dans un fichier suivi par git."""

import html
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "data/processed/corpus.parquet"
LENGTH = 9   # neuf mots de suite identiques : ce n'est plus un hasard


def words(text):
    text = re.sub(r"[A-Za-z0-9+/=]{300,}", " ", text)
    text = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), text)
    text = re.sub(r"<[^>]+>", " ", html.unescape(text)).replace("\\n", " ")
    return re.findall(r"\w+", text.lower())


def runs(tokens):
    return {" ".join(tokens[i:i + LENGTH]) for i in range(len(tokens) - LENGTH + 1)}


@pytest.mark.skipif(not CORPUS.exists(), reason="corpus absent")
def test_no_testimony_in_tracked_files():
    import pandas as pd

    corpus = pd.read_parquet(CORPUS, columns=["testimony", "self_description", "extra_info"])
    known = set()
    for column in corpus:
        for text in corpus[column].dropna().astype(str):
            known |= runs(words(text))
    tracked = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    leaks = {}
    for name in filter(None, tracked.split("\0")):
        path = ROOT / name
        if not path.is_file():
            continue
        raw = path.read_bytes()
        assert path.suffix != ".mp3", f"{name} : une voix de témoignage est suivie par git"
        if b"\0" not in raw[:4000]:
            found = runs(words(raw.decode("utf-8", "replace"))) & known
            if found:
                leaks[name] = sorted(found)[:2]
    assert not leaks, leaks
