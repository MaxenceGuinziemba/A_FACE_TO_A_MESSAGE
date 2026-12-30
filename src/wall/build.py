"""Fabrique le contenu du mur : voix, mots synchronisés, bouche, émotions."""

from __future__ import annotations

import asyncio
import hashlib
import json
from pathlib import Path

from src.analysis.emotion import compute_avatar_params, score_dimensions, sentence_timeline
from src.tts.engine import align, prosody, select_voice, synthesize
from src.tts.text_prep import spoken_text, tokenize
from src.tts.visemes import viseme_track
from src.wall.select import ROOT, read_selection

CONTENT = ROOT / "wall/content"


def describe(row: dict, tokens, voice, words, audio: str) -> dict:
    """Tout ce dont le navigateur a besoin pour jouer un témoignage."""
    spans = align(tokens, words)
    emotions = []
    for start, end, scores in sentence_timeline(row["texte"]):
        first = next((i for i, t in enumerate(tokens) if start <= t.start < end), None)
        if first is not None:
            emotions.append([spans[first][0], {k: round(v, 3) for k, v in scores.items() if v}])
    return {
        "id": row["id"], "audio": audio, "voice": voice.name, "voice_gender": voice.gender,
        "duration": round(words[-1][2], 3),
        "mood": {k: round(v, 3) for k, v in score_dimensions(row["texte"]).items() if v},
        "words": [[t.display, *span] for t, span in zip(tokens, spans)],
        "emotions": emotions,
        "visemes": viseme_track(words),
    }


async def _one(row: dict, gate: asyncio.Semaphore) -> dict:
    tokens = tokenize(row["texte"])
    voice = select_voice(row["id"], row["dimension"], row["genre_voix"])
    params = compute_avatar_params(score_dimensions(row["texte"]))
    # Le nom du fichier dépend du texte et des réglages : rien n'est renvoyé pour rien.
    recipe = json.dumps([spoken_text(tokens), voice.voice_id, prosody(params)], ensure_ascii=False)
    stem = f"{row['id']}-{hashlib.sha256(recipe.encode()).hexdigest()[:8]}"
    audio, timing = CONTENT / f"audio/{stem}.mp3", CONTENT / f"timing/{stem}.json"
    if audio.exists() and timing.exists():
        words = [tuple(w) for w in json.loads(timing.read_text(encoding="utf-8"))]
    else:
        async with gate:
            words = await synthesize(tokens, voice, params, audio)
        timing.parent.mkdir(parents=True, exist_ok=True)
        timing.write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
        print(f"  {row['id']} : {voice.name}, {words[-1][2]:.0f} s")
    return describe(row, tokens, voice, words, f"audio/{stem}.mp3")


async def _all(rows: list[dict]) -> list[dict]:
    gate = asyncio.Semaphore(4)
    results = await asyncio.gather(*(_one(r, gate) for r in rows), return_exceptions=True)
    messages = []
    for row, result in zip(rows, results):
        if isinstance(result, Exception):
            print(f"  ÉCHEC {row['id']} : {result}")
        else:
            messages.append(result)
    return messages


def build(limit: int | None = None) -> Path:
    rows = read_selection()[:limit]
    messages = asyncio.run(_all(rows))
    if not messages:
        raise SystemExit("Aucun témoignage n'a pu être préparé.")
    path = CONTENT / "messages.json"
    path.write_text(json.dumps(messages, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # Un témoignage retiré de la sélection ne doit plus exister dans le contenu publié.
    kept = {Path(m["audio"]).stem for m in messages}
    for file in [*CONTENT.glob("audio/*.mp3"), *CONTENT.glob("timing/*.json")]:
        if limit is None and len(messages) == len(rows) and file.stem not in kept:
            file.unlink()
    print(f"{len(messages)}/{len(rows)} témoignages prêts : {path.relative_to(ROOT)}")
    unread = sum(r["valide"].strip().lower() == "a relire" for r in rows)
    if unread:
        print(f"Attention : {unread} témoignages n'ont pas encore été relus (data/wall/selection.csv).")
    return path
