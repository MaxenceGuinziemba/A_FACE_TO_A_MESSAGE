# Journal de bord — A FACE TO A MESSAGE

> Journal de recherche-création : transformer 20 000 témoignages de solidarité en avatars émotionnels interactifs pour le Musée national de l'histoire de l'immigration.

---

## 10 octobre 2026 — Lancement et premières explorations

### Contexte

Premier jour sur le projet. L'objectif est ambitieux : il s'agit de donner une forme visuelle et vocale à un corpus de ~20 000 messages de familles proposant d'héberger des réfugiés (plateforme « Comme à la maison », Singa). Le livrable final est un mur de visages 3D (4m × 1.15m) pour le Musée de l'immigration.

### Mise en place

J'ai structuré le repo avec une séparation `main` (documentation) / `data-management` (code + données). Le corpus brut vient de 3 fichiers Excel fusionnés. Après nettoyage (suppression des lignes sans texte exploitable), il reste **8 707 messages**.

Le corpus est riche mais hétérogène : certains messages font 2 mots (« avec plaisir »), d'autres plusieurs paragraphes décrivant un appartement. Cette variété pose un vrai défi pour l'analyse émotionnelle — un message court n'est pas moins chargé émotionnellement, mais il contient moins d'indices linguistiques.

→ Notebook : [`notebooks/01_corpus.ipynb`](notebooks/01_corpus.ipynb)

### Première tentative d'analyse émotionnelle (v1) — échec instructif

J'ai testé deux approches complémentaires :

**1. Classification par modèle pré-entraîné** — J'ai utilisé DistilRoBERTa (Hugging Face) pour classifier les émotions. Problème : le modèle est entraîné en anglais. Sur un corpus français de solidarité, il attribue massivement `disgust` (2 302 messages) et `anger` (1 146). C'est un non-sens total pour des messages de type « je souhaite accueillir une famille syrienne ». Leçon : un modèle anglais sur du texte français, même court, produit des résultats inutilisables.

**2. Lexique contextuel français** — J'ai défini 8 dimensions émotionnelles adaptées au corpus (Solidarité, Empathie, Chaleur, Espoir, Urgence, Détermination, Indignation, Tristesse) avec des mots-clés en français. Le concept est bon, mais la première version du lexique est trop limitée (~20 mots par dimension) et les scores sont trop faibles (moyenne ~0.07). Résultat : tous les paramètres avatar sont identiques d'un message à l'autre.

**3. Bug de normalisation** — En plus, j'ai trouvé un bug dans `compute_avatar_params` : les valeurs par défaut (speed=1.0, energy=0.5) étaient ajoutées au cumul pondéré *avant* la division, ce qui faisait monter `voice_speed` jusqu'à 4.2 (maximum autorisé : 1.5).

**Bilan v1** : les trois composants (modèle anglais, lexique trop court, bug normalisation) se combinaient pour produire des paramètres avatar uniformes et incorrects. Il fallait tout reprendre.

---

## 19 octobre 2026 — Correction du pipeline émotionnel

### Décisions prises

Après réflexion, j'ai décidé de ne pas chercher un autre modèle pré-entraîné multilingue pour les émotions. Les raisons :

1. Les modèles d'émotions multilingues (comme XLM-RoBERTa pour les émotions) ne sont pas calibrés pour ce type de corpus. Les datasets d'entraînement (tweets, reviews) ont un registre très différent de témoignages de solidarité.
2. Mes 8 dimensions (Solidarité, Empathie, Chaleur, Espoir...) sont spécifiques à ce projet — aucun modèle pré-existant ne les couvre.
3. Un lexique contextuel bien construit, adapté au vocabulaire réel du corpus, est plus fiable qu'un modèle générique.

J'ai donc supprimé le modèle anglais et concentré mes efforts sur l'enrichissement du lexique français.

### Ce qui a changé

- **Modèle de polarité** (positif/négatif/neutre) : également retiré après vérification. Sur des exemples comme « Je veux venir en aide aux Syriens », il classifiait en « négatif ». Ce type de faux négatif est dangereux pour le projet car il biaiserait les expressions des avatars.
- **Bug normalisation** corrigé : le cumul part désormais de zéro, les valeurs par défaut ne sont utilisées que si aucune dimension n'est détectée, et un clamping strict garantit les plages valides.

→ Notebook : [`notebooks/02_emotion.ipynb`](notebooks/02_emotion.ipynb)

---

## 22 novembre 2026 — Émotions v2, TTS, et premiers avatars

### Lexique contextuel v2

Le lexique a été considérablement enrichi avec deux techniques :

1. **Matching par racines** : au lieu de chercher le mot exact « accueillir », on cherche la racine `accueil` qui matche aussi accueilli, accueillant, accueillons, etc. Ça triple la couverture.
2. **Phrases multi-mots** : « venir en aide », « ouvrir les portes », « tendre la main » — ces expressions composées sont très fréquentes dans le corpus et portent une forte charge émotionnelle.

Résultat : la couverture passe de ~52% à **71.1%** des messages avec au moins une dimension détectée. Les paramètres avatar varient enfin d'un message à l'autre (`voice_speed` : 0.75–1.20, dans la plage valide [0.5, 1.5]).

J'ai aussi utilisé XLM-RoBERTa-large-XNLI en validation zero-shot sur un échantillon de 50 messages pour confirmer la cohérence. Le modèle est trop lent pour le corpus complet (~4s/message), mais il confirme que le lexique contextuel détecte les bonnes dimensions.

→ Module : [`src/analysis/emotion_v2.py`](src/analysis/emotion_v2.py)

### Synthèse vocale (TTS) — trois itérations

La voix est un élément crucial : c'est ce qui fait « parler » les témoignages. J'ai utilisé Edge TTS (Microsoft) qui offre des voix françaises naturelles avec contrôle SSML de la prosodie.

**TTS v1 — voix enfantines.** Première tentative avec un pitch ±50Hz. Résultat : les voix sonnent comme des enfants ou des robots. Le pitch humain adulte varie de quelques Hz, pas de 50. J'ai aussi constaté des troncatures audio quand le texte était découpé phrase par phrase.

**TTS v2 — préparation du texte.** J'ai créé un module de nettoyage (`src/tts/text_prep.py`) pour corriger les élisions manquantes dans les messages originaux (`j ai` → `j'ai`, `l immigration` → `l'immigration`), la correction orthographique (pyspellchecker), et la détection de genre du locuteur (en mode garde-fou : « mon mari » → locutrice probable, mais jamais de certitude).

**TTS v3 — version finale.** Prosodie subtile (pitch ±10Hz, speed ±15%, volume ±15%), texte envoyé en un seul appel API (plus de troncature), 4 voix adultes françaises :
- **Vivienne** — chaleureuse, pour les dimensions empathie/chaleur
- **Denise** — douce et réflexive, pour la tristesse
- **Remy** — engagé et déterminé, pour solidarité/détermination
- **Henri** — assertif, pour urgence/indignation

→ Modules : [`src/tts/engine.py`](src/tts/engine.py), [`src/tts/text_prep.py`](src/tts/text_prep.py)  
→ Démo : [`data/audio/demo/player.html`](data/audio/demo/player.html) — 18 messages audio avec lecteur interactif

### Mur de visages — SVG puis Three.js

**MVP SVG** : premier prototype avec 8 visages en SVG animé. Simple, léger (~100 KB), mais limité en expressivité. Les visages sont des cercles avec des formes géométriques basiques. Ça sert de preuve de concept pour l'interaction (clic → lecture audio + animation).

→ Démo : [`data/audio/demo/wall.html`](data/audio/demo/wall.html)

**Three.js v1-v3 (procédural)** : migration vers le 3D. Construction de visages à partir de primitives Three.js (sphères, tubes, boîtes). Fond noir immersif, halos colorés par émotion, interaction au clic. Plusieurs itérations pour corriger la géométrie (les traits du visage étaient « à l'intérieur » de la tête à cause d'un mauvais z-scaling).

**Three.js v4 (modèle GLB)** : les visages procéduraux ne pouvaient pas être réalistes. J'ai migré vers un modèle 3D pré-existant (FaceCap, modèle d'exemple Three.js) qui possède 52 morph targets ARKit (blend shapes). Le modèle est décompressé et encodé en base64 directement dans le HTML pour fonctionner sans serveur.

Ajouts v4 :
- **Lip sync** : la bouche bouge en synchronisation avec l'audio grâce à Web Audio API (`AnalyserNode` capte l'amplitude vocale → `jawOpen` morph target)
- **Yeux suiveurs** : les iris/pupilles suivent le curseur de la souris via les morph targets directionnels (`eyeLookIn/Out/Up/Down`)
- **Comportement collectif** : quand un visage parle, les 7 autres tournent doucement la tête vers lui (position d'écoute)
- **Expressions émotionnelles** : chaque visage a une expression de repos unique, mappée depuis ses paramètres avatar (smile/frown pour la bouche, brow up/down pour les sourcils, squint/wide pour les yeux)

→ Démo : [`data/audio/demo/wall_3d.html`](data/audio/demo/wall_3d.html)  
→ Script : [`scripts/build_wall_3d.py`](scripts/build_wall_3d.py)

### Audit de sécurité

Avant de publier les démos HTML, j'ai fait un audit rapide :
- **XSS corrigé** dans `build_player.py` : le texte des témoignages était injecté sans échappement dans le HTML. Ajout de `html.escape()`.
- **Code mort supprimé** : patterns regex inutilisés dans `text_prep.py`, variable `Eloise` retirée de la liste des voix.

---

## Réflexions et choix techniques

### Pourquoi Edge TTS et pas Bark ?

Bark (Suno AI) produit des voix beaucoup plus expressives et naturelles, mais nécessite un GPU avec 8+ GB de VRAM. Sur la workstation actuelle (CPU only), la génération serait impraticable (~30s par message × 8 707 = ~72h). Edge TTS est gratuit, rapide (~1s/message), et les voix sont correctes pour un prototype. Bark reste dans la roadmap pour l'installation finale au musée.

### Pourquoi un lexique et pas du deep learning ?

Un modèle supervisé nécessiterait un dataset annoté avec mes 8 dimensions. Annoter manuellement ne serait-ce que 1 000 messages prendrait des dizaines d'heures et ne garantirait pas un meilleur résultat. Le lexique contextuel a l'avantage d'être interprétable (je sais exactement pourquoi un message est classé « solidarité »), modifiable, et rapide. En validation sur l'échantillon zero-shot, le lexique et XLM-RoBERTa concordent dans la majorité des cas.

### Pourquoi Three.js et pas Unity ?

Unity offre un rendu plus réaliste (HDRP, subsurface scattering pour la peau) mais nécessite un build standalone. Three.js tourne directement dans un navigateur, ce qui permet de tester et partager les démos facilement. Pour l'installation finale (écran 4m), Unity sera probablement nécessaire, mais pour la phase de prototypage, Three.js est plus agile.

---

## État au 4 décembre 2026

### Ce qui fonctionne

| Brique | État | Démo |
|--------|------|------|
| Corpus nettoyé (8 707 messages) | ✅ Fait | [`notebooks/01_corpus.ipynb`](notebooks/01_corpus.ipynb) |
| Analyse émotionnelle v2 (71.1% couverture) | ✅ Fait | [`notebooks/02_emotion.ipynb`](notebooks/02_emotion.ipynb) |
| TTS 4 voix françaises + prosodie (v3) | ✅ Fait | [`data/audio/demo/player.html`](data/audio/demo/player.html) |
| Mur 2D SVG animé (MVP) | ✅ Fait | [`data/audio/demo/wall.html`](data/audio/demo/wall.html) |
| Mur 3D Three.js + lip sync + yeux suiveurs | ✅ Fait | [`data/audio/demo/wall_3d.html`](data/audio/demo/wall_3d.html) |
| Audit sécurité (XSS corrigé) | ✅ Fait | — |

### Ce qui reste à faire

- [ ] **Tracking vidéo** : détection de présence du visiteur (OpenCV/MediaPipe) — POC à préparer
- [ ] **Génération batch** : notebook pour générer l'audio des 8 707 messages (~3h avec Edge TTS)
- [ ] **Mur étendu** : passer de 8 à N visages dynamiques
- [ ] **Tests unitaires** (pytest) pour `emotion_v2`, `text_prep`, `engine`
- [ ] **Lip sync avancé** : bibliothèque `wawa-lipsync` pour 15 visèmes distincts au lieu de l'amplitude seule
- [ ] **Modèles variés** : créer 8 visages distincts (MakeHuman/MPFB dans Blender) au lieu du même modèle cloné

### Stack technique

| Composant | Technologie | Choix justifié |
|-----------|-------------|----------------|
| Analyse NLP | Lexique contextuel FR v2 + validation XLM-RoBERTa | Interprétable, adapté au corpus, pas besoin d'annotations |
| TTS | Edge TTS (Microsoft) + SSML | Gratuit, rapide, 4 voix françaises naturelles |
| 3D | Three.js r128 + GLTFLoader | Navigateur, pas de build, démo partageable |
| Modèle 3D | FaceCap (52 morph targets ARKit) | Gratuit, léger (1.8 MB), standard industriel |
| Lip sync | Web Audio API (AnalyserNode) | Zero dépendance, temps réel |
| Data | pandas, numpy, Jupyter | Standard data science |

---

*Journal tenu par Maxence Guinziemba-Prokop — Télécom Paris, projet recherche-création 2026-2027*
