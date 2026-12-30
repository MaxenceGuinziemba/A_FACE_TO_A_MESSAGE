"""Voix : du témoignage au MP3, avec l'instant exact de chaque mot.

Le texte part en un seul appel (pas de découpage) et la prosodie reste subtile :
±10 Hz et ±15 % au maximum. Attention : Edge TTS envoie le texte à Microsoft.
"""

from __future__ import annotations

import asyncio
import hashlib
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import edge_tts

from src.tts.text_prep import Token, spoken_text


@dataclass(frozen=True)
class VoiceProfile:
    name: str
    voice_id: str
    gender: str


VOICES = {v.name: v for v in (
    VoiceProfile("Vivienne", "fr-FR-VivienneMultilingualNeural", "female"),
    VoiceProfile("Denise", "fr-FR-DeniseNeural", "female"),
    VoiceProfile("Remy", "fr-FR-RemyMultilingualNeural", "male"),
    VoiceProfile("Henri", "fr-FR-HenriNeural", "male"),
)}
_GRAVE = {"tristesse", "indignation", "determination"}


def select_voice(message_id: str, dominant: str, gender: str = "unknown") -> VoiceProfile:
    """Choix stable : le même message a toujours la même voix.

    (L'ancienne version utilisait hash(), qui change à chaque lancement de Python.)
    """
    if gender not in ("female", "male"):
        digest = hashlib.sha256(message_id.encode()).digest()
        gender = "female" if digest[0] % 2 else "male"
    if gender == "female":
        return VOICES["Denise" if dominant in _GRAVE else "Vivienne"]
    return VOICES["Henri" if dominant in _GRAVE else "Remy"]


def prosody(params: dict[str, float]) -> dict[str, str]:
    def bounded(value: float, limit: int) -> int:
        return max(-limit, min(limit, round(value)))

    return {
        "rate": f"{bounded((params['voice_speed'] - 1) * 30, 15):+d}%",
        "pitch": f"{bounded(params['voice_pitch'] * 10, 10):+d}Hz",
        "volume": f"{bounded((params['voice_energy'] - .5) * 30, 15):+d}%",
    }


def _letters(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return re.sub(r"[\W_]", "", "".join(c for c in decomposed if not unicodedata.combining(c)))


def align(tokens: list[Token], words: list[tuple[str, float, float]]) -> list[tuple[float, float]]:
    """Donne à chaque mot affiché son début et sa fin dans l'audio."""
    letters, owner = "", []
    for i, token in enumerate(tokens):
        part = _letters(token.spoken)
        letters += part
        owner += [i] * len(part)

    spans: list[list[float] | None] = [None] * len(tokens)
    cursor = 0
    for word, start, end in words:
        part = _letters(word)
        at = letters.find(part, cursor, cursor + len(part) + 30) if part else -1
        if at < 0:
            continue
        for i in {owner[k] for k in range(at, at + len(part))}:
            spans[i] = [min(start, spans[i][0]), max(end, spans[i][1])] if spans[i] else [start, end]
        cursor = at + len(part)

    last, result = 0.0, []
    for span in spans:  # un signe muet prend l'instant du mot précédent
        span = span or [last, last]
        result.append((round(span[0], 3), round(span[1], 3)))
        last = span[1]
    return result


async def synthesize(tokens: list[Token], voice: VoiceProfile, params: dict[str, float],
                     output: Path, attempts: int = 3) -> list[tuple[str, float, float]]:
    """Écrit le MP3 et renvoie [(mot, début, fin)] en secondes."""
    text = spoken_text(tokens)
    for attempt in range(1, attempts + 1):
        audio, words = bytearray(), []
        try:
            stream = edge_tts.Communicate(text, voice.voice_id, boundary="WordBoundary", **prosody(params))
            async for chunk in stream.stream():
                if chunk["type"] == "audio":
                    audio += chunk["data"]
                elif chunk["type"] == "WordBoundary":
                    start = chunk["offset"] / 1e7
                    words.append((chunk["text"], start, start + chunk["duration"] / 1e7))
            if not audio or not words:
                raise RuntimeError("réponse vide")
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(audio)
            return words
        except Exception as error:  # réseau, quota, coupure : on réessaie
            if attempt == attempts:
                raise RuntimeError(f"Edge TTS a échoué pour {output.stem} : {error}") from error
            await asyncio.sleep(1.5 * attempt)
    raise AssertionError("inatteignable")
