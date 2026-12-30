# Architecture

## Préparer (Python, une fois)

| Étape | Module | Résultat |
|---|---|---|
| `sculpt` | `src/wall/sculpt.py` | `wall/assets/bust.bin` : buste, 66 expressions, 23 traits d'identité, coiffures |
| `select` | `src/wall/select.py` | `data/wall/selection.csv` : témoignages variés, filtrés, à relire |
| `voices` | `src/wall/build.py` | `wall/content/` : MP3, mots, sons et émotions datés |

`sculpt` n'est utile que pour modifier la sculpture : `bust.bin` est déjà fourni.

**Relire la sélection.** Dans `selection.csv`, mettre `non` dans la colonne `valide` retire un message, `oui` le confirme.
Relancer ensuite `voices` : seules les voix nouvelles sont générées, et l'audio des messages retirés est effacé.

**Émotions** (`src/analysis/emotion.py`). Huit dimensions, par lexique. `racine*` ne matche qu'en début de mot. La négation
est locale à la proposition. `sentence_timeline` donne un profil par phrase : le visage change pendant le récit.

**Voix** (`src/tts/`). `text_prep` garde le lien entre mot affiché et mot prononcé. `engine` récupère l'instant de chaque
mot auprès d'Edge TTS. `visemes` en déduit les sons du français, puis les formes de bouche. Rhubarb n'est plus utilisé.

## Jouer (navigateur, hors ligne)

| Module | Rôle |
|---|---|
| `director.js` | qui dort, s'éveille, parle, écoute, se transforme |
| `bust.js` | un buste : identité, regard, clignement, respiration |
| `expression.js` | émotions et sons vers les formes du visage |
| `speech.js` | audio, sous-titres mot à mot, coarticulation |
| `visitor.js` | caméra et pointeur, position réelle du visiteur |
| `clay.js`, `skin.js`, `stage.js` | matière, grain de peau, lumière, composition selon l'écran |
| `sculpture.js` | lecture de `bust.bin`, calcul d'une identité |

Points à connaître avant de modifier :

- **Identité hors de la boucle d'images.** `IdentityBake` calcule les traits d'une personne une fois, dans une petite texture. La carte graphique n'anime que les expressions.
- **Le cou est dans le shader.** La tête pivote, les épaules restent. Toute nouvelle matière doit passer par `addNeck`.
- **Les traits ne déforment jamais les yeux.** `steady` transforme toute déformation autour des yeux en déplacement, égal des deux côtés.
- **Les yeux mènent, la tête suit.** Elle ne prend que 40 % du mouvement, et le point regardé est rapproché (`CLOSE`) pour que le suivi se voie de loin.
- **Deux âges.** `makeIdentity` reçoit `trentaine` ou `cinquantaine`. Le trait `age` creuse les plis (sculpture) et les rides (shader).
- **Les yeux reculent quand la paupière se ferme**, sinon ils la traversent.
- **La caméra balaie par fenêtres.** Sur l'image entière, MediaPipe ne voit un visage que s'il occupe environ 12 % de la largeur.
- **La politique de sécurité (CSP) de `index.html` interdit toute connexion extérieure.** Elle bloque la télémétrie de MediaPipe. Ne pas l'assouplir : l'écran d'accueil promet que l'image reste sur l'appareil.
- **Texte du corpus : `textContent`, jamais `innerHTML`.**

`wall/atelier.html` affiche une planche de bustes pour travailler la sculpture :
`atelier.html?close&n=4&zoom=2&seed=c&emotion=tristesse&viseme=aa` (aussi `age`, `sleep`, `voice`, `yaw`, et `lx`, `ly` pour le point regardé).

## Installation au mur

1. Sur la machine du mur : `python -m src.wall serve --kiosk`, puis `d` pour lire la cadence. Viser 50 images/s ou plus.
2. Caméra au-dessus de l'écran, au centre. Si l'écran ne fait pas 4 m, ajouter `?largeur=`.
3. Si le mur est lent : `?rangs=2`, puis `?ombres=non`. Le suivi passe seul sur le processeur si la carte graphique ne voit personne en 8 s (`?suivi=cpu` pour forcer).
4. Couper Internet et vérifier que tout fonctionne encore.
