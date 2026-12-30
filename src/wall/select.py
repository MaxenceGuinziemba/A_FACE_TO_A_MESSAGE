"""Choisir les témoignages du mur : variés, disables à voix haute, anonymes.

Le filtre est volontairement strict : au moindre doute sur une donnée
personnelle, le message est écarté. Il ne remplace pas une relecture humaine.
La sélection est écrite dans data/wall/selection.csv, avec une colonne
« valide » à passer à « non » pour retirer un message du mur.
"""

from __future__ import annotations

import csv
import random
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

from src.analysis.emotion import LEXICON, NO_EVIDENCE, dominant_dimension, score_dimensions
from src.tts.text_prep import detect_speaker_gender

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data/processed/corpus.parquet"
SELECTION = ROOT / "data/wall/selection.csv"
FIELDS = ["valide", "id", "genre_voix", "dimension", "texte"]

_PERSONAL = re.compile(
    r"@|https?:|www\.|\d{4,}|(?:\d\d[ .-]){3,}|\bje m'appelle\b|\bje me (?:nomme|prénomme)\b|"
    r"\bprénoms?\b|\bmon nom\b|\bnotre nom\b|\bappelez|\bcontacte[rz]|\bjoindre au\b|\btéléphone\b|"
    r"\b\d+,? ?(?:bis,? )?(?:rue|avenue|boulevard|place|chemin|impasse|allée)\b|\brue (?:de|du|des)\b|"
    r"\bvillage de\b|\bcommune de\b|\bhabit(?:e|ons) (?:à|au|a)\b",
    re.IGNORECASE)
_SENSITIVE = re.compile(
    r"\b(?:malad\w*|santé|hôpital|hopital|médecin|médica\w*|invalid\w*|infirme|libé|charlie|cancer|handicap\w*|séropositi\w*|dépressi\w*|psychiatr\w*|suicid\w*|viol(?:ée?s?)?|décédée?s?|"
    r"divorc\w*|homosexuel\w*|gay|lesbienne|lgbt\w*|juif|juive|musulmane?s?|catho\w*|chrétien\w*|protestant\w*|"
    r"athée|islam\w*|chômage|chomage|"
    # opinions partisanes, origines et nationalités de la personne
    r"socialiste|communiste|écologiste|de gauche|la gauche|de droite|parti|syndica\w*|élue?|"
    r"origines?|turc|turque|tunisi\w*|algérie\w*|maroc\w*|suisse\w*|belge|portugais\w*|espagnole?|italien\w*|"
    r"polonais\w*|arménien\w*|vietnamien\w*|libanais\w*|"
    # âges, et préférences sur la personne accueillie
    r"\d+ ?(?:ans|mois)|petites? filles?|fillettes?|jeunes? (?:filles?|femmes?)|(?:un )?hommes? seuls?|de préférence)\b",
    re.IGNORECASE)
_ABOUT_SITE = re.compile(
    r"\b(?:site|sites|google|facebook|application|votre (?:association|initiative|action|projet|démarche|organisme)|"
    r"calm|singa|vous (?:êtes|proposez|étiez|félicite)|inscri\w*|formulaire|reportage)\b", re.IGNORECASE)
_LOGISTICS = re.compile(r"\b(?:chambres?|m2|m²|studio|salle de bain|lit|canapé|appartement|étage|métro|gare|wifi|sdb)\b", re.I)

# Majuscules admises en milieu de phrase. Toute autre (prénom, village…) écarte le message.
_KNOWN_CAPITALS = set("""
syrie syrien syriens syrienne syriennes france francais francaise francaises paris europe europeen
europeens europeenne afrique africains irak irakiens iran afghanistan afghans erythree soudan mediterranee
calais allemagne allemands italie grece turquie liban kurdes alep damas singa calm maison noel dieu etat
republique droits homme terre monde refugies refugie migrants aylan aylan arte francophone francophonie
internet facebook orient occident moyen proche nord sud est ouest liberte egalite fraternite humanite
je nous j mon ma notre nos il elle on et mais car pour parce c ce cela les la le l un une des de en a
""".split())


def _fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def rejection_reason(text: str, minimum: int = 90, maximum: int = 420) -> str | None:
    """None si le message peut aller sur le mur, sinon la raison du refus."""
    if not minimum <= len(text) <= maximum:
        return "longueur"
    if _PERSONAL.search(text):
        return "donnée personnelle possible"
    if _SENSITIVE.search(text):
        return "donnée sensible possible"
    if _ABOUT_SITE.search(text):
        return "adressé à la plateforme"
    if len(_LOGISTICS.findall(text)) > 1:
        return "logistique"
    letters = [c for c in text if c.isalpha()]
    if len(letters) < len(text) * 0.7 or sum(c.isupper() for c in letters) > len(letters) * 0.15:
        return "forme"
    if re.search(r"[bcdfghjklmnpqrstvwxz]{6,}|(\w)\1{3,}|\?{2,}|�", text, re.I):
        return "forme"
    if len(set(_fold(text).split()) & {"the", "and", "we", "to", "is", "my"}) > 1:
        return "langue"
    for match in re.finditer(r"(?<![.!?…\n])(?<![.!?…\n] )(?<!^)\b([A-ZÀ-Ý][\w-]+)", text):
        if _fold(match.group(1)) not in _KNOWN_CAPITALS:
            return "nom propre possible"
    return None


def choose(rows: list[dict], count: int, seed: int = 7) -> list[dict]:
    """Répartit les places entre dimensions, puis vise la parité des voix."""
    rng = random.Random(seed)
    groups: dict[str, list[dict]] = defaultdict(list)
    seen: set[str] = set()
    for row in rows:
        key = re.sub(r"\W+", "", _fold(row["texte"]))[:80]
        if key not in seen:
            seen.add(key)
            groups[row["dimension"]].append(row)
    for group in groups.values():
        rng.shuffle(group)
        # Un accord grammatical connu évite de donner la mauvaise voix.
        group.sort(key=lambda r: (r["genre_voix"] == "unknown", -r["score"]))
    chosen: list[dict] = []
    while len(chosen) < count and any(groups.values()):
        for dimension in LEXICON:
            if groups.get(dimension) and len(chosen) < count:
                group = groups[dimension]
                genders = [r["genre_voix"] for r in chosen]
                wanted = "male" if genders.count("male") <= genders.count("female") else "female"
                index = next((i for i, r in enumerate(group[:60]) if r["genre_voix"] == wanted), 0)
                chosen.append(group.pop(index))
    return chosen


def select(count: int = 100, seed: int = 7, force: bool = False, add: int = 0) -> Path:
    import pandas as pd

    current: list[dict] = []
    if add:
        # Les relectures restent telles quelles ; un message refusé ne revient pas.
        if SELECTION.exists():
            with SELECTION.open(encoding="utf-8") as file:
                current = list(csv.DictReader(file))
        count = add
    elif SELECTION.exists() and not force:
        raise SystemExit(f"{SELECTION.relative_to(ROOT)} existe déjà (tes relectures y sont). "
                         "Utilise --add N pour en ajouter, ou --force pour la remplacer.")
    known = {row["id"] for row in current}
    corpus = pd.read_parquet(CORPUS, columns=["id", "testimony"])
    rows, reasons = [], defaultdict(int)
    for item in corpus.itertuples():
        if item.id in known:
            continue
        text = re.sub(r"\s+", " ", str(item.testimony or "")).strip()
        reason = rejection_reason(text)
        if reason:
            reasons[reason] += 1
            continue
        scores = score_dimensions(text)
        dimension = dominant_dimension(scores)
        if dimension == NO_EVIDENCE:
            reasons["aucun indice émotionnel"] += 1
            continue
        rows.append({"id": item.id, "texte": text, "dimension": dimension,
                     "genre_voix": detect_speaker_gender(text), "score": scores[dimension]})
    chosen = choose(rows, count, seed)
    SELECTION.parent.mkdir(parents=True, exist_ok=True)
    with SELECTION.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(current)
        writer.writerows({"valide": "a relire", **row} for row in chosen)
    print(f"{len(rows)} témoignages possibles sur {len(corpus)}, {len(chosen)} retenus, {len(current) + len(chosen)} au total.")
    for reason, n in sorted(reasons.items(), key=lambda kv: -kv[1]):
        print(f"  écartés, {reason} : {n}")
    print(f"À relire : {SELECTION.relative_to(ROOT)}")
    return SELECTION


def read_selection() -> list[dict]:
    if not SELECTION.exists():
        raise SystemExit("Aucune sélection. Lance d'abord : python -m src.wall select")
    with SELECTION.open(encoding="utf-8") as file:
        return [r for r in csv.DictReader(file) if r["valide"].strip().lower() not in ("non", "no", "0")]
