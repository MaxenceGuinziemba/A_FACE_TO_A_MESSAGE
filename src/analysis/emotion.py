"""Indices émotionnels lexicaux, en français.

Ce sont des signaux heuristiques pour animer un visage et une voix. Ils ne
disent rien de certain sur la personne et ne doivent pas être affichés au
public comme une vérité sur le témoignage.
"""

import re
import unicodedata
from collections.abc import Mapping


# Un mot seul est cherché tel quel ; « racine* » accepte toutes ses terminaisons,
# mais seulement en DÉBUT de mot : « heureu* » ne matche plus « malheureusement ».
# Le vocabulaire logistique (chambre, logement, maison) est volontairement absent :
# il décrit l'offre d'hébergement, pas une émotion.
LEXICON = {
    "solidarite": [
        "solidarite", "solidaire*", "citoyen*", "collectif*", "collective*",
        "responsabilite*", "contribu*", "engage*", "mobilis*", "agir", "action",
        "participer", "participe", "benevol*", "volontaire*", "entraide*",
        "humanitaire*", "fraternite", "fraternel*", "altruis*", "militant*",
        "mon devoir", "notre devoir", "faire quelque chose", "concretement",
        "bras ballants", "rester sans rien faire", "a mon echelle",
        "a notre echelle", "tendre la main", "coup de main", "ma pierre",
        "notre pierre", "venir en aide", "envie d'aider", "me rendre utile",
        "nous rendre utiles", "être utile",
    ],
    "empathie": [
        "comprendre", "comprend*", "compren*", "touche", "touchee", "touches",
        "touchees", "me touche", "nous touche", "emu", "emue", "emus", "emouvant*",
        "sensible*", "compassion", "souffr*", "douleur*", "epreuve*", "parcours",
        "imagine*", "imaginer", "a leur place", "humain", "humaine", "humains",
        "humanite", "humanisme", "humaniste*", "dignite", "digne*", "prochain",
        "empathi*", "ecoute", "a l'ecoute", "bouleverse*", "concerne*",
        "êtres humains", "comme nous",
    ],
    "urgence": [
        "choque*", "choc", "urgence*", "urgent*", "insupportable*",
        "inacceptable*", "inadmissible*", "catastroph*", "crise*", "detresse",
        "desespoir", "desespere*", "dramatique*", "immediatement", "vite",
        "maintenant", "ne plus attendre", "ne faut plus attendre",
        "il est temps", "il faut agir", "tout de suite", "au plus vite",
    ],
    "chaleur": [
        "accueil", "accueill*", "acceuil*", "partage", "partager", "partageons",
        "partages", "repas", "amitie*", "convivial*", "bienvenue", "chaleureu*",
        "bienveillan*", "tendresse", "hospitalite", "hospitalier*", "sourire*",
        "souriant*", "joie", "joyeu*", "rire", "rires", "rencontre*",
        "bras ouverts", "ouvrir notre porte", "ouvrir ma porte",
        "ouvrir nos portes", "en famille", "chez nous", "chez moi",
        "echange*", "echanger", "decouvrir", "enrichissant*",
    ],
    "tristesse": [
        "triste*", "tristesse", "pleur*", "larme*", "desole", "desolee",
        "malheureux", "malheureuse*", "malheur*", "terrible*", "drame*",
        "tragedie*", "tragique*", "mort", "morts", "mourir", "meurent", "noyade*",
        "noye*", "aylan", "guerre*", "bombe*", "bombardement*", "tout perdu",
        "perdu", "perdue", "deracine*", "exil*", "deuil", "chagrin", "misere*",
        "solitude", "peine", "abandonne*",
    ],
    "espoir": [
        "espoir*", "esperer", "espere", "esperons", "esperance*", "avenir",
        "futur", "meilleur*", "opportunite*", "reconstruire", "reconstrui*",
        "reconstruction", "nouveau depart", "nouvelle vie", "recommencer",
        "reve", "reves", "rever", "croire", "je crois", "nous croyons",
        "confiance", "optimis*", "positif", "positifs", "positive*",
        "heureux", "heureuse*", "bonheur", "une chance", "la chance",
    ],
    "determination": [
        "decide", "decidee", "decides", "decision", "pret", "prete", "prets",
        "pretes", "volonte", "resolu*", "resolution", "fermement", "convaincu*",
        "conviction*", "evidemment", "evident*", "evidence", "sans hesiter",
        "sans hesitation", "n'hesit*", "absolument", "totalement", "bien sur",
        "tout naturellement", "indispensable*", "determine*", "motive", "motivee",
    ],
    "indignation": [
        "revolte*", "revoltant*", "scandale*", "scandaleu*", "honte", "honteu*",
        "intolerable*", "injuste*", "injustice*", "colere*", "furieux",
        "furieuse*", "indigne", "indignee*", "indignation", "laisser faire",
        "abandon", "racis*", "xenophob*", "inegalite*", "fermer les yeux",
        "tourner le dos", "indifference",
    ],
}

VOICE_MAP = {
    "solidarite": {"pitch": 0.1, "speed": 1.05, "energy": 0.7, "warmth": 0.7},
    "empathie": {"pitch": -0.1, "speed": 0.85, "energy": 0.4, "warmth": 0.9},
    "urgence": {"pitch": 0.3, "speed": 1.2, "energy": 0.85, "warmth": 0.3},
    "chaleur": {"pitch": 0.0, "speed": 0.9, "energy": 0.5, "warmth": 1.0},
    "tristesse": {"pitch": -0.3, "speed": 0.75, "energy": 0.3, "warmth": 0.6},
    "espoir": {"pitch": 0.2, "speed": 1.0, "energy": 0.6, "warmth": 0.8},
    "determination": {"pitch": 0.0, "speed": 0.95, "energy": 0.7, "warmth": 0.5},
    "indignation": {"pitch": 0.4, "speed": 1.15, "energy": 0.9, "warmth": 0.2},
}

FACE_MAP = {
    "solidarite": {"eyebrows": 0.3, "mouth": 0.3, "eyes": 0.8, "gaze": 1.0},
    "empathie": {"eyebrows": 0.1, "mouth": 0.0, "eyes": 0.6, "gaze": 0.8},
    "urgence": {"eyebrows": 0.6, "mouth": -0.2, "eyes": 1.0, "gaze": 1.0},
    "chaleur": {"eyebrows": 0.2, "mouth": 0.6, "eyes": 0.7, "gaze": 0.9},
    "tristesse": {"eyebrows": -0.3, "mouth": -0.5, "eyes": 0.3, "gaze": 0.3},
    "espoir": {"eyebrows": 0.4, "mouth": 0.4, "eyes": 0.9, "gaze": 0.7},
    "determination": {"eyebrows": -0.1, "mouth": 0.0, "eyes": 0.7, "gaze": 1.0},
    "indignation": {"eyebrows": -0.5, "mouth": -0.3, "eyes": 0.9, "gaze": 1.0},
}

NO_EVIDENCE = "non_determinee"

_NEGATIONS = {"pas", "jamais", "aucun", "aucune", "ni", "sans"}
_TOKEN = re.compile(r"\w+")
_CLAUSE_END = re.compile(r"[.,;:!?\n]")
_SENTENCE = re.compile(r"[^.!?\n]+[.!?…]*", re.UNICODE)


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.casefold().replace("’", "'"))
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def _compile(entry: str) -> re.Pattern[str]:
    entry = _normalize(entry)
    if entry.endswith("*"):
        return re.compile(r"(?<!\w)" + re.escape(entry[:-1]) + r"\w*")
    return re.compile(r"(?<!\w)" + re.escape(entry) + r"(?!\w)")


_LEXICON_PATTERNS = {
    dimension: [_compile(entry) for entry in sorted(set(entries), key=len, reverse=True)]
    for dimension, entries in LEXICON.items()
}


def _is_negated(text: str, start: int, matched: str) -> bool:
    """Négation locale : dans la même proposition, quatre mots avant au plus."""
    if set(_TOKEN.findall(matched)) & (_NEGATIONS | {"ne", "n"}):
        return False  # la négation fait partie de l'expression cherchée
    clause = _CLAUSE_END.split(text[max(0, start - 60):start])[-1]
    before = _TOKEN.findall(clause)[-4:]
    if any(word.startswith("hesit") for word in before):
        return False  # « je n'hésite pas à accueillir » est une affirmation
    if "seulement" in before or "que" in before:
        return False  # « pas seulement… », « je ne peux pas que… »
    return bool(_NEGATIONS.intersection(before)) or (
        "plus" in before and bool({"ne", "n"}.intersection(before))
    )


def score_dimensions(text: object) -> dict[str, float]:
    """Return heuristic [0, 1] context scores from French lexical evidence."""
    if not isinstance(text, str) or not text.strip():
        return {dimension: 0.0 for dimension in LEXICON}

    normalized = _normalize(text)
    scores = {}
    for dimension, patterns in _LEXICON_PATTERNS.items():
        matched_spans: list[tuple[int, int]] = []
        for pattern in patterns:
            for match in pattern.finditer(normalized):
                span = match.span()
                overlaps = any(
                    span[0] < end and span[1] > start
                    for start, end in matched_spans
                )
                if not overlaps and not _is_negated(normalized, span[0], match.group()):
                    matched_spans.append(span)
        hits = len(matched_spans)
        scores[dimension] = hits / (hits + 2.0) if hits else 0.0
    return scores


def sentence_timeline(text: str) -> list[tuple[int, int, dict[str, float]]]:
    """Emotional profile over time: one (start, end, scores) triple per sentence.

    A sentence with no evidence inherits a softened version of the previous one,
    so the face relaxes instead of snapping back to neutral.
    """
    timeline: list[tuple[int, int, dict[str, float]]] = []
    previous = {dimension: 0.0 for dimension in LEXICON}
    for match in _SENTENCE.finditer(text):
        if not match.group().strip():
            continue
        scores = score_dimensions(match.group())
        if not any(scores.values()):
            scores = {dimension: value * 0.5 for dimension, value in previous.items()}
        timeline.append((match.start(), match.end(), scores))
        previous = scores
    return timeline


def dominant_dimension(scores: Mapping[str, float]) -> str:
    """Return the strongest dimension, or an explicit marker when none match."""
    if len(scores) == 0:
        return NO_EVIDENCE
    dimension, score = max(scores.items(), key=lambda item: item[1])
    return dimension if score > 0 else NO_EVIDENCE


def compute_avatar_params(scores: Mapping[str, float]) -> dict[str, float]:
    """Map lexical dimensions to bounded avatar controls using weighted means."""
    weights = {
        dimension: max(0.0, float(scores.get(dimension, 0.0)))
        for dimension in LEXICON
    }
    total_weight = sum(weights.values())
    if total_weight == 0:
        voice = {"pitch": 0.0, "speed": 1.0, "energy": 0.5, "warmth": 0.5}
        face = {"eyebrows": 0.0, "mouth": 0.0, "eyes": 0.5, "gaze": 0.5}
    else:
        voice = {
            parameter: sum(
                weights[dimension] * VOICE_MAP[dimension][parameter]
                for dimension in LEXICON
            ) / total_weight
            for parameter in VOICE_MAP["solidarite"]
        }
        face = {
            parameter: sum(
                weights[dimension] * FACE_MAP[dimension][parameter]
                for dimension in LEXICON
            ) / total_weight
            for parameter in FACE_MAP["solidarite"]
        }

    limits = {
        "voice_pitch": (-1.0, 1.0),
        "voice_speed": (0.5, 1.5),
        "voice_energy": (0.0, 1.0),
        "voice_warmth": (0.0, 1.0),
        "face_eyebrows": (-1.0, 1.0),
        "face_mouth": (-1.0, 1.0),
        "face_eyes": (0.0, 1.0),
        "face_gaze": (0.0, 1.0),
    }
    values = {
        **{f"voice_{key}": value for key, value in voice.items()},
        **{f"face_{key}": value for key, value in face.items()},
    }
    return {
        parameter: min(max(value, low), high)
        for parameter, value in values.items()
        for low, high in [limits[parameter]]
    }
