"""Préparer un témoignage pour la voix, sans jamais réécrire la personne.

Règle : ce qui s'affiche est le texte d'origine, mot pour mot. Seule la forme
PRONONCÉE peut changer, et uniquement par des équivalences sûres (« pr » se dit
« pour »). L'ancien correcteur automatique est supprimé : il transformait
« tweeter, retweeter » en « tenter, retenter ».
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Abréviations et coquilles fréquentes du corpus : la prononciation est certaine.
SPOKEN = {
    "pr": "pour", "ds": "dans", "qd": "quand", "tt": "tout", "ts": "tous",
    "bcp": "beaucoup", "nb": "nombre", "vs": "vous", "ns": "nous", "svp": "s'il vous plaît",
    "tjrs": "toujours", "tjs": "toujours", "pb": "problème", "rdv": "rendez-vous",
    "qq": "quelques", "qqn": "quelqu'un", "qqs": "quelques", "qqch": "quelque chose",
    "qlq": "quelques", "c-à-d": "c'est-à-dire", "càd": "c'est-à-dire", "min": "minutes",
    "mn": "minutes", "asso": "association", "assos": "associations",
    "km": "kilomètres", "m2": "mètres carrés", "m²": "mètres carrés", "&": "et", "+": "plus",
    "€": "euros", "=": "égale", "%": "pour cent",
    "acceuil": "accueil", "acceuillir": "accueillir", "acceuilir": "accueillir",
    "accueuillir": "accueillir", "acceuille": "accueille", "imigration": "immigration",
    "refugiés": "réfugiés", "refugies": "réfugiés", "réfugies": "réfugiés",
    "refugié": "réfugié", "refugiées": "réfugiées", "apartement": "appartement",
    "hébergment": "hébergement", "oportunité": "opportunité", "media": "média", "medias": "médias",
}
_ELISION = {"j", "l", "n", "d", "s", "m", "t", "c", "qu", "jusqu", "lorsqu", "puisqu", "quelqu"}
_SILENT = re.compile(r"[\U00010000-\U0010ffff\u2300-\u23ff\u2600-\u27bf\ufe0f\u200d*_#<>|\\^~\[\]{}«»\"“”]")
_CORE = re.compile(r"^([^\w&+€=%²]*)(.*?)([^\w&+€=%²]*)$", re.DOTALL)


@dataclass(frozen=True)
class Token:
    display: str   # exactement ce que la personne a écrit
    spoken: str    # ce que la voix prononce (vide si rien)
    start: int     # position dans le texte d'origine


def _speak(raw: str) -> str:
    raw = _SILENT.sub("", raw.replace("’", "'"))
    raw = re.sub(r"(?i)^([jlndsmtc]|qu)[.´`](?=[aàâeéèêiîoôuûyh])", r"\1'", raw)  # « j.admire »
    before, core, after = _CORE.match(raw).groups()
    if not core:  # « ! » et « ? » isolés portent l'intonation
        before, after = "", raw
    prefix, core_word = "", core
    if "'" in core:
        head, tail = core.split("'", 1)
        if head.lower() in _ELISION:
            prefix, core_word = head + "'", tail
    replacement = SPOKEN.get(core_word.lower())
    if replacement:
        core_word = replacement.capitalize() if core_word[:1].isupper() else replacement
    core_word = re.sub(r"(?<=\w)/(?=\w)", " ou ", core_word)
    if len(core_word) > 3 and core_word.isupper():
        core_word = core_word.capitalize()  # sinon la voix épelle les lettres
    core_word = re.sub(r"(?<=[^\W\d]{2})([.!?…,;:]+)(?=[^\W\d])", r"\1 ", core_word)
    after = re.sub(r"\.{2,}", "…", after)
    after = re.sub(r"([!?.,;:])\1+", r"\1", after)
    after = "".join(c for c in after if c in ".,;:!?…)")
    return (("(" if "(" in before else "") + prefix + core_word + after).strip()


def tokenize(text: str) -> list[Token]:
    """Découpe le texte en gardant le lien entre l'affiché et le prononcé."""
    tokens = [Token(m.group(), _speak(m.group()), m.start()) for m in re.finditer(r"\S+", text)]
    # « j ai » : l'élision perdue est rendue à la voix, pas à l'affichage.
    out: list[Token] = []
    for i, token in enumerate(tokens):
        following = tokens[i + 1].spoken if i + 1 < len(tokens) else ""
        if token.spoken.lower() in _ELISION and re.match(r"[aàâeéèêiîoôuûyh]", following, re.I):
            token = Token(token.display, token.spoken + "'", token.start)
        out.append(token)
    return out


def spoken_text(tokens: list[Token]) -> str:
    text = " ".join(t.spoken for t in tokens if t.spoken).replace("' ", "'")
    text = re.sub(r"\s+([.,;:!?…)])", r"\1", text).strip()
    return text if text.endswith((".", "!", "?", "…")) else text + "."


# ── Indices de genre pour choisir la voix ───────────────────────────────────

_I_AM = (r"\b(?:je suis|j'étais|je serais|je serai|je me sens|je me sentais|je reste)"
         r"(?: \w+ment| très| tres| si| aussi| tellement| plus| trop| bien| assez| donc| moi-même)* ")
_FEMALE = [
    r"\bmon mari\b", r"\ben tant que (?:mère|maman|femme)\b",
    _I_AM + r"(?:une |la )?(?:mère|maman|femme|étudiante|retraitée|enseignante|infirmière|française)\b",
    _I_AM + r"(?!musée)\w+(?:ée|euse|ive|sante|ciente)\b",
    _I_AM + r"(?:ravie|prête|contente|seule|émue|convaincue|sûre|certaine)\b",
]
_MALE = [
    r"\bma femme\b", r"\bmon épouse\b", r"\ben tant que (?:père|papa)\b", r"\ben tant qu'homme\b",
    _I_AM + r"(?:un |le )?(?:père|papa|homme|étudiant|retraité|enseignant|infirmier|français)\b",
    _I_AM + r"\w+(?:é|eux|if|scient)\b",
    _I_AM + r"(?:ravi|prêt|content|seul|ému|convaincu|sûr|certain)\b",
]


def detect_speaker_gender(text: str) -> str:
    """Accord grammatical à la première personne : 'female', 'male' ou 'unknown'."""
    lowered = (text or "").lower().replace("’", "'")
    female = sum(bool(re.search(p, lowered)) for p in _FEMALE)
    male = sum(bool(re.search(p, lowered)) for p in _MALE)
    if female == male:
        return "unknown"
    return "female" if female > male else "male"
