"""Du mot français aux formes de bouche.

Edge TTS donne l'instant exact de chaque mot. On déduit ensuite les sons par
règles d'orthographe, puis on répartit la durée du mot entre eux. C'est plus
juste que Rhubarb, dont le modèle acoustique est entraîné sur l'anglais.
"""

from __future__ import annotations

import re

_VOWEL = "aeiouyàâäéèêëîïôöùûüœ"

# (motif, sons). Le premier motif qui matche à la position courante gagne.
_RULES: list[tuple[str, list[str]]] = [
    (r"eaux?|aux(?!\w)|au", ["O"]), (r"œu|oeu", ["EU"]), (r"œ", ["E"]),
    (r"(?<=[^q])ouill", ["U", "I"]), (r"oui", ["U", "I"]), (r"où|oû|ou", ["U"]),
    (r"oin", ["U", "E"]), (r"oî|oi|oy", ["U", "aa"]),
    (rf"(?<=[{_VOWEL}])ill?(?=es?$|e|$)", ["I"]), (r"(?:eu|ue)ill?", ["EU", "I"]),
    (r"(?<=\w)ill", ["I", "I"]),
    (r"eû|eu", ["EU"]),
    (rf"(?:ain|ein|aim|yn|ym|in|im)(?![{_VOWEL}nm])", ["E"]),
    (r"ien(?![eant])", ["I", "E"]),
    (r"ent$", []),
    (rf"(?:an|am|en|em)(?![{_VOWEL}nm])", ["AN"]),
    (rf"(?:on|om)(?![{_VOWEL}nm])", ["ON"]),
    (rf"(?:un|um)(?![{_VOWEL}nm])", ["E"]),
    (r"tion", ["SS", "I", "ON"]),
    (r"ch|sch", ["CH"]), (r"ph", ["FF"]), (r"gn", ["nn", "I"]), (r"th", ["DD"]),
    (r"qu|q|ck", ["kk"]), (r"gu(?=[eéèêi])", ["kk"]), (r"g(?=[eéèêiy])", ["CH"]),
    (r"c(?=[eéèêiy])|ç|ss|sc(?=[ei])", ["SS"]), (r"cc?|k|gg?", ["kk"]), (r"j", ["CH"]),
    (r"x", ["kk", "SS"]), (r"[sz]", ["SS"]), (r"bb?|pp?|mm?", ["PP"]), (r"ff?|v|w", ["FF"]),
    (r"tt?|dd?", ["DD"]), (r"nn?|ll?", ["nn"]), (r"rr?", ["RR"]), (r"h", []),
    (r"ai|aî|ei|é|è|ê|ë", ["E"]), (r"a|à|â|ä", ["aa"]), (r"o|ô|ö", ["O"]),
    (r"u|û|ù|ü", ["U"]), (r"i|î|ï|y", ["I"]),
    (r"e(?=[^\W\d]{2})", ["E"]), (r"e", ["EU"]),
]
_COMPILED = [(re.compile(pattern), sounds) for pattern, sounds in _RULES]

# Mots outils où l'orthographe trompe.
_EXCEPTIONS = {
    "et": ["E"], "est": ["E"], "es": ["E"], "les": ["nn", "E"], "des": ["DD", "E"],
    "mes": ["PP", "E"], "ses": ["SS", "E"], "ces": ["SS", "E"], "tes": ["DD", "E"],
    "femme": ["FF", "aa", "PP"], "femmes": ["FF", "aa", "PP"], "monsieur": ["PP", "EU", "SS", "I", "EU"],
    "eu": ["U"], "ont": ["ON"], "sont": ["SS", "ON"], "font": ["FF", "ON"], "vont": ["FF", "ON"],
    "avec": ["aa", "FF", "E", "kk"], "sens": ["SS", "AN", "SS"], "pays": ["PP", "E", "I"],
    "aide": ["E", "DD"], "aider": ["E", "DD", "E"], "ville": ["FF", "I", "nn"], "mille": ["PP", "I", "nn"],
    "villes": ["FF", "I", "nn"], "tranquille": ["DD", "RR", "AN", "kk", "I", "nn"],
    "temps": ["DD", "AN"], "gens": ["CH", "AN"], "souvent": ["SS", "U", "FF", "AN"],
    "moment": ["PP", "O", "PP", "AN"], "vent": ["FF", "AN"], "cent": ["SS", "AN"],
}
_WEIGHT = {"PP": .75, "FF": .9, "DD": .6, "nn": .7, "kk": .65, "SS": 1.0, "CH": 1.0, "RR": .6,
           "aa": 1.3, "E": 1.15, "I": 1.0, "O": 1.2, "U": 1.1, "EU": 1.0, "AN": 1.5, "ON": 1.5}
_UNITS = ("zéro un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze "
          "seize dix-sept dix-huit dix-neuf").split()
_TENS = {20: "vingt", 30: "trente", 40: "quarante", 50: "cinquante", 60: "soixante", 80: "quatre-vingt"}


def number_words(n: int) -> str:
    if n < 20:
        return _UNITS[n]
    if n < 100:
        base = n // 10 * 10 if n // 10 not in (7, 9) else (n // 10 - 1) * 10
        rest = n - base
        return _TENS[base] + (f" {_UNITS[rest]}" if rest else "")
    if n < 1000:
        head = "cent" if n < 200 else f"{_UNITS[n // 100]} cent"
        return head + (f" {number_words(n % 100)}" if n % 100 else "")
    if n < 1_000_000:
        head = "mille" if n < 2000 else f"{number_words(n // 1000)} mille"
        return head + (f" {number_words(n % 1000)}" if n % 1000 else "")
    return " ".join(_UNITS[int(d)] for d in str(n))


def word_sounds(word: str) -> list[str]:
    word = word.lower().replace("’", "'")
    if word in _EXCEPTIONS:
        return list(_EXCEPTIONS[word])
    parts = re.findall(r"\d+|[^\W\d_]+", word)
    if len(parts) > 1 or (parts and parts[0].isdigit()):
        out: list[str] = []
        for part in parts:
            if part.isdigit():
                for w in re.split(r"[ -]", number_words(int(part))):
                    out += word_sounds(w)
            else:
                out += word_sounds(part)
        return out
    if not parts:
        return []
    w = parts[0]
    if len(w) == 1 and w in "jlmtscnd":
        w, tail = w + "", ""
    else:
        # Terminaisons muettes : -er/-ez se dit « é », e final, consonnes finales.
        w = re.sub(r"(?<=\w)(er|ez)$", "é", w) if len(w) > 3 else w
        if not re.search(r"(?:[aeiou]n|[ao]m|[ei]n)$", w):
            verb = re.search(r"[^aeiou]ent$", w) and not w.endswith("ment")
            if verb:
                w = w[:-3]
            elif w.endswith("ment"):
                w = w[:-1]
            else:
                w = re.sub(r"(?<=\w)(?:e?s|[tdxpz]s?|s)$", "", w) if len(w) > 2 else w
                w = re.sub(r"(?<=\w\w)e$", "", w)
    sounds: list[str] = []
    i = 0
    while i < len(w):
        for pattern, produced in _COMPILED:
            match = pattern.match(w, i)
            if match and match.end() > i:
                sounds += produced
                i = match.end()
                break
        else:
            i += 1
    return sounds


def viseme_track(words: list[tuple[str, float, float]]) -> list[list]:
    """[(mot, début, fin)] en secondes -> [[début, fin, visème], …]."""
    track: list[list] = []
    for word, start, end in words:
        sounds = word_sounds(word)
        if not sounds or end <= start:
            continue
        total = sum(_WEIGHT[s] for s in sounds)
        cursor = start
        for sound in sounds:
            stop = cursor + (end - start) * _WEIGHT[sound] / total
            if track and track[-1][2] == sound and cursor - track[-1][1] < 0.01:
                track[-1][1] = round(stop, 3)
            else:
                track.append([round(cursor, 3), round(stop, 3), sound])
            cursor = stop
    return track
