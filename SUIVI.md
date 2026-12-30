# Journal de bord : A FACE TO A MESSAGE

> Maxence Guinziemba-Prokop, Télécom Paris, projet recherche-création 2026-2027  
> Encadrement : Dana Diminescu, Mickael Bouhier  
> Partenaires : HI Paris!, CNRS, Musée national de l'histoire de l'immigration

---

## 10 octobre 2026 : Lancement du projet

### Le brief

Le projet m'a été présenté par Dana Diminescu avec un corpus de ~20 000 messages de familles proposant d'héberger des réfugiés, collectés sur la plateforme « Comme à la maison » (Singa). L'idée est de transformer ces témoignages en une installation artistique interactive au Musée de l'immigration, un mur de visages animés qui « parlent » les messages aux visiteurs.

Le pipeline que j'ai imaginé à ce stade : **TEXTE → ÉMOTIONS → VOIX → VISAGE ANIMÉ → INTERACTION VISITEUR**.

### Exploration du corpus

Le corpus brut vient de 3 fichiers Excel (Familles 1, Familles 2, Nouvelle Plateforme). J'ai écrit un notebook Jupyter pour les fusionner et les nettoyer. Après suppression des lignes vides ou sans texte exploitable, il reste **8 707 messages**.

Les messages étaient très hétéroges. Certains messages font 2 mots (« avec plaisir »), d'autres sont des paragraphes entiers. Cette variété pose un vrai problème pour l'analyse automatique.

→ [`notebooks/01_corpus.ipynb`](notebooks/01_corpus.ipynb)

![Distribution du corpus : longueur des témoignages, répartition par source, couverture des champs texte](docs/img/corpus_distribution.png)

### Première tentative d'analyse émotionnelle 

J'ai appliqué DistilRoBERTa (Hugging Face) directement sur le corpus. **Résultat catastrophique** : `disgust` sur 2 302 messages, `anger` sur 1 146. Pour « je souhaite accueillir une famille syrienne chez moi », c'est absurde. Le problème : le modèle est entraîné sur de l'anglais. Les mots français sont hors distribution.

J'ai alors construit un **lexique contextuel français** avec 8 dimensions adaptées à ce corpus : Solidarité, Empathie, Chaleur, Espoir, Urgence, Détermination, Indignation, Tristesse. Pas les émotions d'Ekman (joie/peur/colère...), qui ne capturent pas les nuances de ce registre solidaire.

---

## 19 octobre 2026 : Reprise du pipeline émotionnel

### Pourquoi pas un modèle pré-entraîné multilingue ?

J'ai hésité (GoEmotions traduit, par exemple), mais j'ai décidé de rester sur le lexique :

1. **Dimensions spécifiques** : « Solidarité » et « Chaleur » n'existent dans aucun modèle standard
2. **Registre unique** : les modèles sont entraînés sur des tweets ou des avis produits, pas sur des témoignages de solidarité
3. **Interprétabilité** : avec un lexique, je sais *pourquoi* un message est classé « solidarité ». Avec un modèle neuronal, c'est une boîte noire

J'ai aussi retiré le classifieur de polarité qui classait « Je veux venir en aide aux Syriens » comme négatif.

### Corrections techniques

- Bug de normalisation corrigé : le cumul part de zéro, les défauts ne s'appliquent que si aucune émotion n'est détectée
- Clamping strict sur toutes les plages de paramètres avatar
- Tests unitaires ajoutés pour `compute_avatar_params`

→ [`notebooks/02_emotion.ipynb`](notebooks/02_emotion.ipynb) (recalculé de zéro)

![Radar des indices lexicaux moyens sur les 8 dimensions émotionnelles. Chaleur domine (~0.12), suivie de Solidarité (~0.05)](docs/img/emotion_radar.png)

---

## 22 novembre 2026 : Sprint émotions v2 + TTS + premiers avatars

### Lexique contextuel v2 : de 52% à 71% de couverture

Deux techniques efficaces sur ce corpus :

1. **Matching par racines** : la racine `accueil` matche « accueillir, accueilli, accueillant... ». Vérifié manuellement l'absence de faux positifs.
2. **Expressions multi-mots** : « venir en aide », « ouvrir les portes », « tendre la main ».

Couverture : **71.1%** des messages (au moins une dimension détectée). *Chiffre corrigé le 30 décembre : 59,5 %.* Les 29% restants sont des messages très courts ou factuels (« 2 chambres disponibles »), ce qui est normal.

Validation croisée avec XLM-RoBERTa-large-XNLI en zero-shot sur 50 messages : concordance majoritaire avec le lexique. Le modèle prend ~4s/message, donc utilisé uniquement en validation.

→ [`src/analysis/emotion_v2.py`](archive/src/analysis/emotion_v2.py)

### Synthèse vocale : trois versions

J'ai choisi Edge TTS (Microsoft) : gratuit, rapide, bonnes voix françaises avec contrôle SSML.

| Version | Problème | Solution |
|---------|----------|----------|
| v1 | Pitch ±50Hz, voix d'enfants | Réduire à ±10Hz |
| v2 | Découpage par phrase, troncatures audio | Envoyer le texte complet en un appel |
| v3 ✅ | Stable | Prosodie subtile (pitch ±10Hz, speed ±15%, volume ±15%) |

4 voix adultes françaises sélectionnées pour leur timbre :
- **Vivienne** : chaleureuse (empathie, chaleur)
- **Denise** : douce (tristesse)
- **Remy** : engagé (solidarité, détermination)
- **Henri** : assertif (urgence, indignation)

La sélection se fait automatiquement selon la dimension émotionnelle dominante du message.

→ [`src/tts/engine.py`](src/tts/engine.py), [`src/tts/text_prep.py`](src/tts/text_prep.py)  
→ Démo : [`data/audio/demo/player.html`](data/audio/demo/player.html) (lecteur interactif, 18 messages audio)

### Premiers visages animés

**MVP en SVG** : mur de 8 visages 2D interactifs. Cercles + formes géométriques basiques. L'intérêt : valider le concept (clic → parle) avant de passer au 3D.

→ [`data/audio/demo/wall.html`](data/audio/demo/wall.html)

![POC v1 : mur de 8 visages SVG interactifs, chaque émotion a sa couleur](docs/img/poc_wall_svg.png)

**Migration Three.js** : reconstruction en 3D. Les traits du visage (yeux, bouche, sourcils) étaient invisibles parce qu'ils se trouvaient géométriquement *à l'intérieur* de la sphère. Il a fallu ajuster l'aplatissement et les positions z.

**Passage au modèle GLB (v4)** : les primitives Three.js (sphères, tubes, boîtes) ne seront jamais réalistes. Après avoir étudié les options (Ready Player Me, MakeHuman, VRoid, Sketchfab), j'ai opté pour le modèle **FaceCap** (exemples Three.js). 

**Lip sync** : Web Audio API avec `AnalyserNode` qui capture l'amplitude en temps réel. Je mappe cette amplitude sur `jawOpen` + `mouthOpen` + des micro-expressions. Ce n'est pas un vrai lip sync phonémique (la bouche s'ouvre en rythme, sans former les syllabes), mais l'effet est convaincant.

→ [`data/audio/demo/wall_3d.html`](data/audio/demo/wall_3d.html)  
→ [`scripts/build_wall_3d.py`](archive/scripts/build_wall_3d.py)

![POC v4 : mur 3D avec modèle GLB FaceCap, 52 morph targets, lip sync, yeux suiveurs](docs/img/poc_wall_3d.png)

---

## 30 décembre 2026 : Le chœur d'argile

> Entrée rédigée avec Claude, à relire et à compléter avec mes propres mots.

### Le constat

Le mur du 6 décembre montrait une seule tête clonée huit fois, avec une couleur de peau fixée par émotion. C'était un stéréotype involontaire, que le cadrage éthique du projet demandait d'éviter. L'ajout de cheveux ne réglait rien.

### Le choix : une seule argile

Des bustes sculptés, tous dans la même terre. Les traits viennent de l'identifiant du message, jamais de son émotion. Quand un témoignage se termine, l'argile devient quelqu'un d'autre. Pendant qu'une personne parle, les autres se tournent vers elle.

![Le chœur sur le mur de 4 m](docs/img/mur_4m.png)

### Deuxième passe sur les visages

Après un premier essai : des yeux alignés, un grain de peau, des visages plus symétriques mais jamais parfaits, et deux âges (la trentaine, 50 à 60 ans). Le suivi du regard ne se voyait pas, car la tête faisait tout le mouvement. Ce sont maintenant les yeux qui partent d'abord.

### Trois erreurs découvertes

1. **Le chiffre de 71,1 % était faux.** La recherche par racines trouvait `don` dans « donc » et `heureu` dans « malheureusement ». Après correction, et sans le vocabulaire du logement : **59,5 %**.
2. **Le correcteur orthographique réécrivait les témoignages** (« tweeter, retweeter » lu « tenter, retenter »). Il est supprimé : l'écran montre le texte d'origine.
3. **Rhubarb ne recevait jamais le texte**, et son modèle est anglais. Le lip sync part maintenant de l'instant de chaque mot et des règles du français.

### Ce qui reste à vérifier

La fluidité et la caméra sur la vraie machine, avec de vraies personnes. Les émotions n'ont toujours pas de validation humaine.

→ [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md), `python -m src.wall serve`

---

## Réflexions et choix de conception

### Edge TTS plutôt que Bark

Bark (Suno AI) produit des voix plus expressives (intonations, hésitations, rires), mais nécessite un GPU (8+ GB VRAM, ~30s/message). Sur CPU, le corpus complet prendrait ~72h. Edge TTS : gratuit, ~1s/message. Bark reste dans la roadmap si des GPU sont disponibles.

### Three.js plutôt que Unity

Unity offrirait un meilleur rendu (HDRP, subsurface scattering), mais c'est un build standalone, pas ouvrable dans un navigateur. Three.js permet de partager une démo en envoyant un fichier HTML. Pour le prototypage, c'est beaucoup plus agile. Pour l'installation finale au musée (écran 4m × 1.15m), Unity sera probablement nécessaire.

### Outils IA utilisés

J'ai utilisé Claude comme assistant de programmation pour :
- La refonte du 30 décembre : sculpture, mur, voix, sélection, tests et documentation (choix de direction : les miens)
- La génération de code boilerplate (structure HTML, configuration Three.js)
- Le débogage (identification du bug de normalisation)

---

## État au 6 décembre 2026 (avant la refonte)

### Briques fonctionnelles

| Brique | État | Livrable | Lien |
|--------|------|----------|------|
| Corpus nettoyé | ✅ | 8 707 messages en Parquet | [`01_corpus.ipynb`](notebooks/01_corpus.ipynb) |
| Analyse émotionnelle v2 | ✅ | 71.1% couverture, 8 dimensions | [`emotion_v2.py`](archive/src/analysis/emotion_v2.py) |
| TTS v3 | ✅ | 4 voix françaises, prosodie SSML | [`engine.py`](src/tts/engine.py) |
| Préparation texte | ✅ | Élisions, orthographe, genre | [`text_prep.py`](src/tts/text_prep.py) |
| Player audio | ✅ | 18 démos avec lecteur HTML | [`player.html`](data/audio/demo/player.html) |
| Mur SVG (MVP) | ✅ | 8 visages 2D interactifs | [`wall.html`](data/audio/demo/wall.html) |
| Mur 3D Three.js | ✅ | GLB réaliste, lip sync spectral, yeux shader | [`wall_3d.html`](data/audio/demo/wall_3d.html) |
| Yeux réalistes | ✅ | ShaderMaterial iris/pupille/reflet cornéen | |
| Lip sync spectral | ✅ | FFT 5 bandes, détection phonétique (plosives, voyelles, fricatives) | |
| Avatars diversifiés | ✅ | 8 peaux, genre M/F, architecture multi-modèles | |
| Face tracking POC | ✅ | MediaPipe webcam, yeux suivent visiteur | [`tracking_poc.html`](data/audio/demo/tracking_poc.html) |
| Sécurité | ✅ | XSS corrigé, code mort nettoyé | |

### Prochaines étapes

- [ ] **Modèles GLB distincts** : 8 avatars avec cheveux intégrés (Avaturn / MakeHuman) → `data/models/avatars/`
- [ ] **Génération batch** : audio pour les 8 707 messages (~3h Edge TTS)
- [ ] **Lip sync spectral dans tracking POC** : même système que wall_3d
- [ ] **Mur étendu** : grille dynamique N visages
- [ ] **Tests** : pytest pour les modules core

---

*Dernière mise à jour : 30 décembre 2026*
