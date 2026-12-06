# CONTEXT — A FACE TO A MESSAGE

## Vision du projet
Transformer 20 000 temoignages de solidarite en avatars emotionnels 3D interactifs pour le Musee de l'immigration.
Installation : Mur 4m x 1.15m au Musee national de l'histoire de l'immigration.

**Pipeline** : TEXTE -> EMOTIONS (8 dimensions) -> VOIX (TTS) -> VISAGE ANIME (3D) -> INTERACTION VISITEUR

---

## Structure du repo

```
A_FACE_TO_A_MESSAGE/
├── src/
│   ├── analysis/emotion_v2.py      — Analyse emotions (lexique FR v2)
│   ├── tts/engine.py               — Moteur TTS (Edge TTS, 4 voix)
│   └── tts/text_prep.py            — Nettoyage texte (elisions, orthographe)
├── notebooks/
│   ├── 01_corpus.ipynb             — Chargement et nettoyage corpus
│   └── 02_emotion.ipynb            — Pipeline emotions v2
├── scripts/
│   ├── build_wall_3d.py            — Assembleur HTML (375 lignes, lit les JS modules)
│   ├── js/                         — Modules JS du mur 3D (1 fichier = 1 feature)
│   │   ├── audio.js        (35L)   — Web Audio context, lerp, amplitude
│   │   ├── lipsync.js      (82L)   — Rhubarb visemes + analyse spectrale
│   │   ├── eyes.js        (101L)   — Morph targets emotion, shader disque iris
│   │   ├── gaze.js        (239L)   — Webcam MediaPipe, tracking regard visiteur
│   │   ├── hair.js        (463L)   — 18 styles de cheveux proceduraux
│   │   ├── setup.js       (311L)   — Scene, camera, GLB, creation visages
│   │   └── animation.js   (431L)   — Dwell-to-speak, respiration, blink, boucle animate
│   ├── generate_lipsync.py         — Genere lipsync_data.json via Rhubarb CLI
│   ├── build_player.py             — Genere player HTML audio
│   └── build_wall.py               — Genere mur 2D SVG
├── tools/
│   └── rhubarb                     — Rhubarb Lip Sync v1.13.0 (binaire Linux)
├── data/
│   ├── processed/corpus.parquet    — 8 707 messages nettoyes
│   └── audio/demo/                 — 18 MP3 + lipsync_data.json + HTML generes
├── PROJET_HISTORIQUE.md            — Mettre a jour AVANT chaque commit
├── SUIVI.md                        — Journal detaille jour par jour
└── README.md                       — Vue d'ensemble
```

---

## Architecture 3D — Mur de visages (wall_3d.html)

### Comment ca fonctionne

`build_wall_3d.py` lit les 7 fichiers JS de `scripts/js/`, les injecte dans un template HTML avec les donnees (FACES, MODEL_B64, LIPSYNC), et produit un fichier HTML self-contained (~3.5 MB).

### Contraintes techniques
- **Three.js r128** via script tags (pas ES modules)
- Compatible **file://** (pas de serveur requis pour l'affichage)
- **FaceCap GLB** : modele unique avec 52 morph targets ARKit, clone 8 fois
- Tout en base64 dans le HTML (modele + audio)
- Python f-string templating : `{` JS -> `{{`, `}` JS -> `}}`

### Features implementees
- **8 visages** (4x2 grid) avec emotions distinctes, cheveux, yeux
- **Traits genres** : morphs feminins/masculins selon la voix TTS
- **Yeux** : disques plats CircleGeometry + ShaderMaterial (iris/pupil/sclera)
- **Dwell-to-speak** : regard fixe webcam 1.5s sur un visage -> declenchement audio
- **Lip sync hybride** : Rhubarb (forme bouche) x analyse spectrale (intensite)
- **Webcam tracking** : MediaPipe Face Mesh, tous les avatars regardent le visiteur
- **Respiration + clignement** automatiques

### Pour regenerer
```bash
python3 scripts/build_wall_3d.py
# Output : data/audio/demo/wall_3d.html
# Tester : python3 -m http.server 8000 puis http://localhost:8000/data/audio/demo/wall_3d.html
```

---

## Regles importantes

### 1. Avant CHAQUE commit/push
Mettre a jour PROJET_HISTORIQUE.md :
- Nouvelle phase si grosse feature
- Livrables ajoutes
- Metriques mises a jour
- Roadmap actualisee (fait / en cours)
- Date de derniere mise a jour

### 2. Convention de commits
```
Type: Description courte

Body avec details si necessaire

Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>
```
Types : `Add`, `Fix`, `Update`, `Refactor`, `Remove`

### 3. Branch strategy
- `main` -> docs uniquement
- `data-management` -> code + donnees (branche active)
- `feat/poc-demos` -> branche courante pour les POCs 3D

---

## Parametres Avatar (reference)

### Voice (4 params)
- `voice_pitch` : [-1, 1] -> +/-10Hz
- `voice_speed` : [0.5, 1.5] -> +/-15%
- `voice_energy` : [0, 1] -> +/-15% volume
- `voice_warmth` : [0, 1] -> pause 200-600ms

### Face (4 params)
- `face_eyebrows` : [-1, 1] -> hauteur/inclinaison
- `face_mouth` : [-1, 1] -> frown <-> smile
- `face_eyes` : [0, 1] -> fermes <-> ecarquilles
- `face_gaze` : [0, 1] -> bas <-> haut

### 8 dimensions emotionnelles
Solidarite, Empathie, Chaleur, Espoir, Urgence, Determination, Indignation, Tristesse

---

## Stack technique

**NLP** : XLM-RoBERTa, spaCy, lexique FR v2 (~200 patterns)
**TTS** : Edge TTS (4 voix adultes), pyspellchecker
**3D** : Three.js r128 (script tags, file://), GLTFLoader, FaceCap GLB (52 morph targets ARKit, base64), Web Audio API
**Lip sync** : Rhubarb Lip Sync v1.13.0 (offline, visemes A-H) + analyse spectrale runtime
**Webcam** : MediaPipe Face Mesh (468 landmarks, iris tracking)
**Data** : pandas, numpy, Jupyter

---

## Etat actuel (Dec 6, 2026)

### FAIT
- Corpus 8 707 messages
- Emotions v2 (71.1% couverture)
- TTS v3 (4 voix adultes, prosodie subtile)
- Avatar 2D SVG + 3D Three.js
- 18 demos audio + lipsync JSON
- Mur 3D : 8 visages, cheveux, yeux, genre, webcam tracking, dwell-to-speak
- Refactoring modulaire : 7 fichiers JS (1 fichier = 1 feature)
- Lip sync hybride (Rhubarb visemes + spectral)

### EN COURS
- Lip sync : ameliorer la combinaison visemes/spectral (pas encore optimal)
- Tests du refactoring modulaire en navigateur

### NEXT
- Lip sync parfait (fine-tuning du mapping Rhubarb -> ARKit)
- Avatars plus varies (modeles GLB distincts, pas juste clones)
- Optimisation Three.js (LOD, instancing pour N visages)
- Tests unitaires (pytest)

---

## Bugs connus a eviter

- Ne PAS ajouter les defauts avant division dans `compute_avatar_params`
- Ne PAS utiliser pitch +/-50Hz (voix enfantines)
- Ne PAS decouper texte par phrases pour TTS (troncature)
- TOUJOURS utiliser `html.escape()` dans les builders HTML (XSS)
- Three.js z-positions : features DEVANT la tete (z > z_head_front)
- Python f-strings : `{` -> `{{` et `}` -> `}}` dans le JS template
- Yeux : les disques plats marchent, les spheres non (renderOrder)
- eyeSquint (ferme les paupieres) pas eyeWide (trop effrayant)

---

*Context mis a jour le 6 decembre 2026*
