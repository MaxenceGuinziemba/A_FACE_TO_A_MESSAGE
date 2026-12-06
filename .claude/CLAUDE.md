# A FACE TO A MESSAGE — Instructions Claude

## Projet
Transformer 20 000 temoignages de solidarite en avatars emotionnels 3D interactifs.
Installation : Mur 4m x 1.15m au Musee de l'immigration.

**Pipeline** : TEXTE -> EMOTIONS -> VOIX -> VISAGE ANIME -> INTERACTION VISITEUR

---

## Context a lire en debut de session

**OBLIGATOIRE** : Lire `.claude/PROJECT_CONTEXT.md` pour :
- Structure du repo (scripts/js/ = 7 modules, build_wall_3d.py = assembleur)
- Architecture 3D et contraintes (Three.js r128, file://, script tags)
- Etat actuel du projet
- Stack technique
- Bugs connus a eviter

---

## REGLE ABSOLUE : Mise a jour historique

**AVANT CHAQUE COMMIT/PUSH** :

1. **Mettre a jour** `PROJET_HISTORIQUE.md` avec :
   - Nouvelle phase si grosse feature
   - Livrables ajoutes
   - Roadmap actualisee (fait / en cours)
   - Metriques du projet
   - Date de mise a jour
2. **Commit** avec message descriptif + attribution

---

## Conventions

### Commits
```
Type: Description courte

Details optionnels

Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>
```

Types : `Add`, `Fix`, `Update`, `Refactor`, `Remove`

### Branch
- `main` -> docs uniquement
- `data-management` -> code + donnees
- `feat/poc-demos` -> branche courante pour les POCs 3D

### Avant generation
- Nettoyer `__pycache__` : `find . -name "__pycache__" -exec rm -rf {} + 2>/dev/null`
- Tester sur 2-3 messages avant batch complet

---

## Bugs a eviter absolument

1. **Normalisation avatar params** : Ne PAS ajouter defauts avant division
2. **TTS pitch** : Ne PAS depasser +/-10Hz (risque voix enfantines)
3. **TTS texte** : Envoyer texte complet en un appel (pas de decoupage)
4. **HTML builders** : TOUJOURS utiliser `html.escape()` (XSS)
5. **Three.js z-positions** : Features DEVANT la tete (z > z_head_front)
6. **Python f-strings** : `{` -> `{{` et `}` -> `}}` dans le JS embeded
7. **Yeux** : disques plats CircleGeometry, PAS de spheres (renderOrder broken)
8. **Paupieres** : eyeSquint (naturel), PAS eyeWide (effrayant)

---

## Architecture JS modulaire (mur 3D)

Le mur 3D est construit par `scripts/build_wall_3d.py` qui assemble 7 fichiers JS :

| Fichier | Role | Lignes |
|---------|------|--------|
| `scripts/js/audio.js` | Web Audio, lerp, amplitude | 35 |
| `scripts/js/lipsync.js` | Rhubarb visemes + spectral | 82 |
| `scripts/js/eyes.js` | Morph targets, shader iris | 101 |
| `scripts/js/gaze.js` | Webcam MediaPipe tracking | 239 |
| `scripts/js/hair.js` | 18 styles cheveux proceduraux | 463 |
| `scripts/js/setup.js` | Scene, GLB, creation visages | 311 |
| `scripts/js/animation.js` | Dwell, respiration, boucle | 431 |

Le builder injecte les donnees (FACES, MODEL_B64, LIPSYNC) et produit un HTML self-contained.

Pour regenerer : `python3 scripts/build_wall_3d.py`
Pour tester : `python3 -m http.server 8000` puis ouvrir `data/audio/demo/wall_3d.html`

---

## Fichiers cles

| Fichier | Role | Frequence mise a jour |
|---------|------|----------------------|
| `PROJET_HISTORIQUE.md` | Historique projet | **Avant chaque commit** |
| `SUIVI.md` | Journal detaille | Quotidien |
| `README.md` | Vue d'ensemble | Rarement |
| `.claude/PROJECT_CONTEXT.md` | Context de session | Apres grosse feature |

---

## Etat actuel (Dec 6, 2026)

**Fait** :
- Corpus 8 707 messages, emotions v2, TTS v3
- Mur 3D : 8 visages, cheveux, yeux, genre, webcam, dwell-to-speak
- Lip sync hybride (Rhubarb + spectral)
- Refactoring modulaire (7 JS modules)

**A faire** :
- Tester le refactoring en navigateur
- Ameliorer lip sync (combinaison visemes/spectral pas optimale)
- Avatars plus varies (modeles GLB distincts)
- Optimisation pour N visages

---

*Instructions mises a jour le 6 decembre 2026*
