# A FACE TO A MESSAGE — Historique du projet

> **Objectif** : Transformer 20 000 témoignages de solidarité en avatars émotionnels interactifs  
> **Installation** : Mur de visages 3D (4m × 1.15m) au Musée national de l'histoire de l'immigration  
> **Pipeline** : TEXTE → ÉMOTIONS → VOIX → VISAGE ANIMÉ → INTERACTION VISITEUR

---

## 🎯 Vision globale

Chaque témoignage devient un **visage sculptural** qui parle avec sa propre voix émotionnelle. Les visiteurs s'approchent du mur, un visage les interpelle, raconte son histoire. Le visage s'anime : la bouche bouge, les yeux expriment, les sourcils réagissent. L'émotion du témoignage se lit visuellement et s'entend vocalement.

**8 dimensions émotionnelles** mappées sur chaque avatar :
- Solidarité, Empathie, Chaleur, Espoir → expressions ouvertes, voix chaleureuses
- Urgence, Détermination, Indignation, Tristesse → expressions tendues, voix marquées

---

## 📚 Stack technique

| Catégorie | Technologies & Usages |
|-----------|----------------------|
| **Core NLP & Emotion** | **XLM-RoBERTa** (Hugging Face) : validation multilingue zero-shot<br>**Lexique contextuel français v2** : 8 dimensions (cf au dessus)<br>**spaCy** : tokenisation et lemmatisation |
| **Text-to-Speech** | **Edge TTS** (Microsoft) : 4 voix adultes françaises (Vivienne, Denise, Remy, Henri)<br>**pyspellchecker** : correction orthographique<br>Prosodie SSML : pitch ±10Hz, speed ±15%, volume ±15% |
| **Avatar & Visuel** | **Three.js r128** (script tags, compatible file://) : rendu 3D temps réel (WebGL)<br>**GLTFLoader** + modèle **FaceCap** (52 ARKit morph targets)<br>**Rhubarb Lip Sync** v1.13.0 : visèmes pré-calculés × **Web Audio API** spectral temps réel<br>**MediaPipe Face Mesh** : face tracking webcam + dwell-to-speak<br>**SVG animé** : version 2D légère (MVP) |
| **Data & Infra** | **pandas, numpy** : traitement du corpus de 8 707 messages<br>**Jupyter** : notebooks interactifs |
| **Perspectives** | **Bark (Suno AI)** : synthèse vocale ultra-expressive (nécessite un GPU)<br>**Unity / Blender** : création d'avatars 3D photoréalistes pour l'installation finale<br>**OpenCV / MediaPipe** : détection de la présence des visiteurs |

---

## 📅 Chronologie

### 🟢 Phase 1 : Setup & Données (Oct 10)
**Objectif** : Corpus propre, pipeline de base

✅ **Réalisé** :
- Repo GitHub structuré (`main` docs, `data-management` code)
- Corpus nettoyé : **8 707 messages** (3 sources Excel fusionnées)
- Notebooks Jupyter opérationnels
- Documentation complète (README, PROJECT, SETUP, DATA_PIPELINE)

📦 **Livrables** :
- `data/processed/corpus.parquet` (8 707 lignes)
- `notebooks/01_corpus.ipynb`

---

### 🔴 Phase 2 : Émotions v1 (Oct 10-19)
**Objectif** : Analyser émotions + générer paramètres avatar

❌ **Problèmes** :
1. **Modèle anglais sur texte français** : prédominance erronée des émotions `disgust` et `anger`
2. **Scores du lexique insuffisants** : paramètres de l'avatar figés à 0.0 / 0.5
3. **Erreur de normalisation** : `voice_speed = 4.2` (au lieu du maximum recommandé de 1.5)

📊 **Stats v1 (bugguées)** :
- 64% positif, 18% neutre, 17% négatif ← faux négatifs massifs
- Couverture lexique : ~52% (faible)
- Paramètres avatar : variance = 0 (tous identiques)

---

### 🟢 Phase 3 : Émotions v2 (Oct 19 - Nov 1)
**Objectif** : Pipeline français fiable, paramètres qui varient

✅ **Corrections** :
1. **Remplacement du modèle anglais** : transition vers le lexique v2 et validation par XLM-RoBERTa
2. **Lexique v2 : 3× plus de patterns**
   - Racines (accueil → accueillir, accueilli, accueillant…)
   - Phrases multi-mots ("venir en aide", "ouvrir les portes")
   - ~25 racines + ~20 phrases par dimension
3. **Bug normalisation fixé**
   - v1 : ajouts cumulatifs des valeurs par défaut entraînant une dérive des résultats
   - v2 : initialisation à zéro avec intégration des valeurs par défaut uniquement si aucune émotion n'est détectée
   - Clamping strict des plages

📊 **Stats v2 (corrigées)** :
- Couverture : **71.1%** (vs 52% en v1)
- Paramètres avatar : **variance > 0** pour tous les params
- Exemple : `voice_speed` ∈ [0.75, 1.20] (plage valide [0.5, 1.5])

📦 **Livrables** :
- `src/analysis/emotion_v2.py` : module réutilisable
- `notebooks/02_emotion.ipynb` : pipeline complet d'analyse
- `data/processed/corpus_with_emotions.parquet`

---

### 🟢 Phase 4 : TTS v1-v3 (Nov 1 - Nov 12)
**Objectif** : Voix françaises expressives, mapping émotions → prosodie

| Version TTS | Caractéristiques et avancées | Point d'attention / Bilan |
|-------------|------------------------------|---------------------------|
| **TTS v1** | Edge TTS, 5 voix, prosodie large (pitch ±50Hz) | ❌ Tonalités vocales trop enfantines |
| **TTS v2** | Préparation du texte (élisions, orthographe) et détection du genre<br>Détection du genre (par exemple, « mon mari » oriente vers une voix féminine) | ❌ Troncatures audio dues au découpage par phrases |
| **TTS v3** | Texte traité en un seul appel, prosodie subtile (pitch ±10Hz, vitesse ±15%), 4 voix adultes<br>Correction orthographique des élisions (transformation de `l'imigration` en `l'immigration`) | ✅ Solution finale validée et répartition équilibrée des voix |

📦 **Livrables** :
- `src/tts/engine.py` : moteur de synthèse vocale
- `src/tts/text_prep.py` : nettoyage et corrections textuelles
- `data/audio/demo/` : ensemble de 18 fichiers MP3 et lecteur HTML interactif
- `scripts/build_player.py`

---

### 🟢 Phase 5 : Avatar 3D Three.js (Nov 12-23)
**Objectif** : Mur de masques sculpturaux 3D photoréalistes

**v1** (Nov 22) :
- 8 masques 3D, halos colorés, fond noir immersif
- ❌ **Ajustement requis** : les éléments de la bouche et des sourcils manquaient de visibilité en raison du positionnement sur l'axe Z

**v2** (Nov 23) :

✅ **Corrections géométrie** :
- Aplatissement du visage (z-scale 0.55 contre 0.85) pour faire ressortir les traits
- Sourcils épais (0.05 vs 0.035), positionnés à z=0.58
- Bouche tube élargi (0.025 vs 0.02), z=0.58
- Yeux cavités creuses + pupilles lumineuses (z=0.62)
- Fix animation sourcils (baseY stocké, pas de drift)

✨ **Features v2** :
- **Interaction au clic** : le visage s'anime, prononce le texte et le halo lumineux oscille
- Idle breathing, float léger, rotation subtile
- Parallax camera (souris)
- Hover glow
- Rim lights (contour lumineux)

**v3** (Nov 23) :

✅ **Géométrie humaine** :
- Sculpture procédurale du crâne : menton effilé, pommettes, arcade sourcilière, arête nasale
- Yeux réalistes 3 couches : sclère (blanc), iris (couleur émotion), pupille (noire + glow)
- Paupière supérieure avec ombre portée
- Sourcils courbés (ExtrudeGeometry + bevel)
- Nez anatomique (bridge + narines)
- Lèvres supérieure et inférieure distinctes (au lieu d'un tube unique)
- Clignement des yeux (~4s par cycle, déphasé par visage)

✨ **Features v3** :
- **Yeux suiveurs** : toutes les pupilles/iris suivent le curseur en temps réel (conversion mouse → world coords via unproject)
- **Comportement idle réactif** : quand un visage parle, les autres tournent la tête et les yeux vers le speaker, avec halos atténués
- **Transitions douces** : toutes les animations utilisent lerp (pas de sauts brusques)
- Éclairage enrichi : key light + fill light directionnels

**v4** (Nov 23) :

✅ **Migration vers modèle GLB réaliste** :
- Remplacement de TOUTE la géométrie procédurale par le modèle **FaceCap** (Three.js, 325 KB)
- **52 morph targets ARKit** : expressions faciales complètes (sourcils, bouche, yeux, joues, nez)
- Three.js **r128** avec `<script>` tags classiques (compatible file://)
- GLTFLoader + `parse()` sur modèle base64-encodé (aucun serveur nécessaire)
- 8 clones du modèle, différenciés par couleur émissive + expression de repos

✨ **Lip sync audio** :
- **Web Audio API** : `AnalyserNode` capte l'amplitude vocale en temps réel
- Mapping amplitude → `jawOpen` + `mouthOpen` + `mouthFunnel` + micro-expressions
- Sourcils, joues et nez réagissent aussi pendant la parole
- `createMediaElementSource()` connecte les `<audio>` base64 existants

✨ **Eye gaze via morph targets** :
- 8 morph targets directionnels (`eyeLookIn/Out/Up/Down_L/R`)
- Yeux suivent la souris (idle) ou le speaker (quand un visage parle)
- Rotation des globes oculaires (objets `eyeLeft`/`eyeRight`) en complément

✨ **Expression émotionnelle par visage** :
- Mapping `face_eyebrows` → `browOuterUp` / `browDown` + `browInnerUp`
- Mapping `face_mouth` → `mouthSmile` / `mouthFrown`
- Mapping `face_eyes` → `eyeSquint` / `eyeWide`
- Micro-expressions idle (sourire subtil oscillant)

**v5** (Déc 4) :

✅ **Yeux réalistes — ShaderMaterial** :
- Remplacement du matériau plat par un **ShaderMaterial** iris/pupille/reflet cornéen
- Rendu basé sur l'angle du vertex normal vs caméra (pas de géométrie enfant)
- Iris avec dégradé + rim foncé, pupille noire, highlight spéculaire
- Détection des meshes yeux par **parent bone name** (meshes sans nom dans le GLB)

✅ **Lip sync hybride Rhubarb × Spectral** :
- **Rhubarb Lip Sync v1.13.0** : timeline de visèmes (A-H) pré-calculée offline pour chaque audio
- 8 formes de bouche ARKit : lèvres fermées (A/M,B,P), ouvert léger (B/K,S,T), ouvert large (C,D/voyelles), arrondi (E/O,OU), dents-lèvre (F/F,V), vélaire (G), voyelle longue (H/L)
- Lookup par `audio.currentTime` → recherche binaire dans la timeline → forme courante
- **Analyse spectrale temps réel** (Web Audio FFT) : module l'intensité des formes Rhubarb
- Détection plosives (chute d'énergie → mouthClose), sibilantes (4-8kHz → lèvres pressées)
- Résultat : forme de bouche précise (Rhubarb) × amplitude naturelle (spectral)

✅ **Avatars diversifiés** :
- 8 tons de peau, couleurs d'yeux, roughness différents par émotion
- **Genre M/F** basé sur la voix TTS (Vivienne/Denise = F, Henri/Remy = M)

**v6** (Déc 6) :

🔄 **Refactoring avatars — architecture multi-modèles** :
- Suppression des cheveux procéduraux (450 lignes, résultat non satisfaisant)
- Infrastructure multi-modèles : chaque avatar peut charger un GLB distinct (`data/models/avatars/{dim}.glb`)
- Fallback automatique sur le modèle FaceCap par défaut si pas de modèle dédié
- Chargement asynchrone des modèles (Promise-based)
- Préservation des modèles dédiés (textures, cheveux intégrés) quand disponibles

✅ **Face tracking webcam (POC)** :
- MediaPipe Face Landmark Detection via CDN
- Yeux du visage 3D suivent le visiteur via la caméra
- POC séparé : `tracking_poc.html` (nécessite serveur HTTP)

**v7** (Déc 6) :

✅ **Yeux et expressions** :
- Disques plats (CircleGeometry) pour les yeux, rayon agrandi (0.14) pour sclera bien visible
- Paupières fermées : `eyeSquint` 0.2-0.3 sur tous les presets (remplacement `eyeWide`)
- Sourcils épais (3 tubes superposés par sourcil) + 14 cils supérieurs courbés + 6 cils inférieurs
- Expressions chaleureuses : sourire léger (`mouthSmile`), fossettes (`mouthDimple`), joues remontées (`cheekSquint`)
- Émotions négatives adoucies (urgence, détermination, indignation moins agressifs)

✅ **Dwell-to-speak webcam** :
- Regard fixé sur un visage pendant 1.5s → déclenche automatiquement la parole
- Anneau de progression SVG vert autour du visage ciblé avec label (émotion + décompte)
- Zone de détection élargie (rayon 2.5) pour faciliter le ciblage
- Tous les avatars regardent l'utilisateur en permanence (y compris celui qui parle)
- Rotation tête et amplitude yeux augmentées pour regard plus marqué

✅ **Lip sync hybride Rhubarb × Spectral** :
- Rhubarb donne la **forme** de bouche (quel phonème), spectral donne l'**intensité** (combien ouvrir)
- 8 formes ARKit mappées depuis les visèmes Rhubarb (A-H)
- Détection sibilantes et plosives en complément spectral
- Lissage inter-formes pour transitions naturelles

📦 **Livrables** :
- `data/audio/demo/wall_3d.html` (~3497 KB)
- `data/audio/demo/tracking_poc.html` (2398 KB)
- `scripts/build_wall_3d.py`
- `scripts/build_tracking_poc.py`
- `scripts/generate_lipsync.py`
- `tools/rhubarb` (binaire lip sync)

---

### 🟢 Phase 6 : Le chœur d'argile (Déc 30)
**Objectif** : passer du prototype à une installation cohérente, hors ligne, sur portable et sur le mur 4 m × 1,15 m

✅ **Réalisé** :
- **Sculpture** : bustes modelés par script depuis MPFB (66 expressions, 23 traits d'identité, coiffures). Une seule argile, aucune couleur de peau : la couleur n'est plus associée à une émotion
- **Mur vivant** : 17 bustes sur portable, 35 sur le mur, à parts égales entre la trentaine et 50-60 ans. Ils dorment, s'éveillent, écoutent la personne qui parle, puis l'argile devient quelqu'un d'autre
- **Visages, deuxième passe** : grain de peau, rides, yeux symétriques et iris lisibles. Les yeux mènent le regard, la tête suit
- **Lip sync français** : instant de chaque mot (Edge TTS) puis règles de prononciation. Remplace Rhubarb, qui n'a jamais reçu le texte à cause d'un identifiant mal découpé
- **Sous-titres** mot à mot, avec le texte d'origine
- **Caméra** : balayage par fenêtres, position du visiteur en mètres, connexions extérieures bloquées
- **Sélection** : 2 167 témoignages passent le filtre de vie privée, 100 retenus, à relire

🔧 **Erreurs corrigées** :
- **Couverture émotionnelle** : 71,1 % → **59,5 %**. L'ancien chiffre comptait « donc » comme solidarité, « malheureusement » et « beaucoup » comme espoir, et le vocabulaire du logement comme chaleur
- **Correcteur orthographique supprimé** : il réécrivait les témoignages (« tweeter, retweeter » devenait « tenter, retenter »)
- **Voix instables** : le choix changeait à chaque lancement de Python
- **Intonation** : les « ! » et « ? » précédés d'une espace sont bien transmis à la voix
- **Expressions** : plus de sourire ajouté à la tristesse, plus d'yeux écarquillés

📦 **Livrables** : `wall/`, `src/wall/`, `src/tts/visemes.py`, `docs/ARCHITECTURE.md`, 63 tests. Anciens prototypes dans `archive/`

🔒 **Vie privée** : le dépôt étant public, les témoignages (voix, pages de démo, sorties de notebooks, citations) ont été retirés de tout l'historique git. Un test empêche leur retour

⚠️ **Non vérifié** : fluidité sur une vraie carte graphique, caméra avec de vrais visiteurs, émotions sans validation humaine

---

## 🎨 Paramètres du système Avatar

### Voice (4 paramètres → TTS)
| Param | Plage | Mapping TTS | Exemple |
|-------|-------|-------------|---------|
| `voice_pitch` | [-1, 1] | ±10Hz | Urgence → +5Hz |
| `voice_speed` | [0.5, 1.5] | ±15% | Tristesse → 0.85 |
| `voice_energy` | [0, 1] | ±15% volume | Indignation → +12% |
| `voice_warmth` | [0, 1] | Pause 200-600ms | Chaleur → 550ms |

### Face (4 paramètres → Géométrie 3D)
| Param | Plage | Impact visuel | Exemple |
|-------|-------|---------------|---------|
| `face_eyebrows` | [-1, 1] | Hauteur + inclinaison | Tristesse → -0.3 (baissés) |
| `face_mouth` | [-1, 1] | Courbure (frown ↔ smile) | Espoir → +0.4 (sourire) |
| `face_eyes` | [0, 1] | Ouverture (fermés ↔ écarquillés) | Urgence → 0.9 (grands ouverts) |
| `face_gaze` | [0, 1] | Direction (bas ↔ haut) | Détermination → 1.0 (droit devant) |

### Mapping Émotions → Paramètres (poids)
Exemple : **Urgence**
```python
{
  'voice_pitch': +0.3,   # Voix plus aiguë
  'voice_speed': +0.2,   # Parle plus vite
  'voice_energy': +0.4,  # Volume élevé
  'face_eyebrows': +0.2, # Sourcils levés
  'face_eyes': +0.5,     # Yeux écarquillés
  'face_gaze': +0.3      # Regard direct
}
```

---

## 🗓️ Roadmap

### ✅ Fait (Déc 4)
- [x] Corpus nettoyé (8 707 messages)
- [x] Pipeline émotions français fiable (v2)
- [x] TTS 4 voix françaises + prosodie subtile (v3)
- [x] Avatar 2D SVG animé (MVP)
- [x] Avatar 3D Three.js (modèle GLB réaliste, 52 morph targets ARKit)
- [x] 18 démos audio + 2 players HTML
- [x] Yeux réalistes (ShaderMaterial iris/pupille/reflet)
- [x] Lip sync spectral phonétique (FFT temps réel, détection plosives/voyelles/fricatives)
- [x] Avatars diversifiés (8 peaux, genre M/F, architecture multi-modèles)
- [x] Face tracking webcam POC (MediaPipe)
- [x] Audit sécurité (XSS fixé, code mort supprimé)

### ✅ Fait (Déc 30)
- [x] Mur dynamique, bustes distincts, lip sync français, suivi du visiteur, mode exposition hors ligne
- [x] Tests automatiques (Python et JavaScript)

### 🎯 Prochaines étapes
- [ ] Relire les 100 témoignages retenus
- [ ] Mesurer la fluidité et la portée de la caméra sur la machine du mur
- [ ] Annoter un échantillon pour valider les émotions
- [ ] Expérience : même message, visages différents (question de la ressemblance)
- [ ] Multilinguisme

### 🚀 Vision long terme
- [ ] **Interaction visiteur** : détection de présence (OpenCV/MediaPipe)
  - Approche du visiteur : réveil progressif des visages
  - Geste de la main : sélection d'un visage spécifique
- [ ] **Bark TTS** (GPU) : voix ultra-expressives pour l'installation finale
- [ ] **Unity / Blender** : avatars 3D photoréalistes sous réserve de budget GPU
- [ ] **Installation physique** : écran de 4 m × 1,15 m et système audio spatialisé
- [ ] **Mode exposition** : lecture automatique en boucle et rotation des messages
- [ ] **Analytics** : suivi des contenus les plus consultés et durée moyenne d'écoute

---

## 🔬 Évolutions possibles

### Qualité audio
- **Bark (Suno AI)** : synthèse vocale de pointe aux émotions accentuées
  - Prérequis : GPU 8GB+ VRAM
  - Temps : ~8-10h pour 8 707 messages (vs 3h Edge TTS)
  - Qualité : voix presque humaines, intonations naturelles

### Visuel 3D
- **Unity HDRP** : rendu photoréaliste en temps réel
  - Peau translucide, subsurface scattering
  - Morphing facial procédural (blend shapes)
- **Blender + Cycles** : pré-rendu vidéo à haute définition
  - 1 vidéo par message (lourd : ~10GB pour 8 707 vidéos)

### Interaction avancée
- **Kinect / RealSense** : suivi de la posture et des mouvements du visiteur
  - Visage "suit" du regard
  - Adaptation selon la distance : l'intensité vocale augmente à l'approche du visiteur
- **Reconnaissance vocale** : possibilité pour le visiteur de poser des questions directes
  - RAG (Retrieval-Augmented Generation) sur le corpus
  - Représentation personnalisée : réponse du modèle de langage en incarnant le témoignage choisi

### Multi-sensorialité
- **Haptique** : vibrations au sol associées aux messages à forte charge émotionnelle
- **Ambiance lumineuse** : variation des teintes de la pièce selon l'émotion dominante
- **Expérience olfactive** : diffusion d'ambiances subtiles (phase de test)

---

## 📊 Métriques du projet (Déc 4, voir la phase 6 pour les valeurs corrigées)

| Métrique | Valeur |
|----------|--------|
| **Messages corpus** | 8 707 |
| **Couverture émotionnelle** | 71.1% (1+ dimension détectée) |
| **Audio générés** | 18 démos (8 dimensions × 2-3 messages) |
| **Voix françaises** | 4 (Vivienne, Denise, Remy, Henri) |
| **Paramètres avatar** | 8 (4 voix + 4 face) |
| **Architecture avatars** | Multi-modèles (1 GLB par émotion, fallback FaceCap) |
| **Lip sync** | Spectral FFT (5 bandes, détection phonétique) |
| **Commits GitHub** | 15+ sur `data-management` / `feat/poc-demos` |
| **Notebooks** | 2 (corpus + émotions) |
| **Scripts Python** | 5 (`build_wall_3d`, `build_tracking_poc`, `generate_lipsync`, `emotion_v2`, `engine`) |
| **Lignes de code** | ~4 000 (Python + JS) |

---

## 🎓 Contexte académique

**Étudiant** : Maxence GUINZIEMBA-PROKOP  
**Institution** : Télécom Paris (Alternant IA/SD)  
**Année** : 2026-2027 (Semestre 1)  
**Type** : Projet recherche-création

**Encadrement** :
- Dana Diminescu — dana.diminescu@telecom-paris.fr
- Mickael Bouhier — mickael.bouhier@telecom-paris.fr

**Partenaires** :
- HI Paris! (centre interdisciplinaire Polytechnique-HEC)
- CNRS
- Musée national de l'histoire de l'immigration

**Corpus source** : Plateforme « Comme à la maison » (Singa), regroupant 20 000 témoignages anonymes de familles proposant l'accueil de réfugiés

---

## 🔗 Liens utiles

- **Dépôt GitHub** : `MaxenceGuinziemba/A_FACE_TO_A_MESSAGE`
- **Branch principale** : `data-management` (code + données)
- **Démos** :
  - `python -m src.wall serve` : le mur actuel
  - `data/audio/demo/player.html` : lecteur audio à 18 cartes
  - `data/audio/demo/wall.html` : mur 2D SVG animé
  - `data/audio/demo/wall_3d.html` : mur 3D Three.js
- **Docs** :
  - `README.md` : vue d'ensemble du projet
  - `SUIVI.md` : journal d'avancement au quotidien
  - `docs/PROJECT.md` : contexte global du projet

---

*Document mis à jour le 30 décembre 2026 (phase 6, le chœur d'argile)*
