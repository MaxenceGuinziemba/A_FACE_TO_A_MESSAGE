# A Face to a Message

**Donner un visage aux messages.** À partir de 2015, des milliers de personnes ont écrit à la plateforme
« Comme à la maison » (Singa) pour proposer d'accueillir des réfugiés. Ce projet transforme leurs mots en un
chœur de visages d'argile qui s'éveillent quand on approche, regardent la personne, et parlent.

![Le chœur sur un ordinateur portable](docs/img/mur_portable.png)

Projet de recherche-création, Télécom Paris, 2026-2027. Destination : mur tactile de 4 m × 1,15 m.

## Lancer le mur

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python -m src.wall vendor     # une fois : suivi du visage, pour fonctionner hors ligne
python -m src.wall select     # choisit 100 témoignages -> data/wall/selection.csv, À RELIRE
python -m src.wall voices     # génère les voix (Internet requis)
python -m src.wall serve      # ouvre le mur
```

`select` a besoin de `data/processed/corpus.parquet`, produit par `notebooks/01_corpus.ipynb`. Le corpus n'est pas public : aucun témoignage ne doit entrer dans ce dépôt (`tests/test_privacy.py` le vérifie).

| Sur l'installation | |
|---|---|
| Plein écran, sans question au démarrage | `python -m src.wall serve --kiosk` |
| Toucher un visage | il parle ; le toucher encore l'arrête |
| Regarder un visage (caméra) | il parle au bout de 1,7 s |
| Clavier | flèches et Entrée, Échap, `f` plein écran, `c` caméra, `d` diagnostic |
| Ajouter 20 témoignages en gardant les relectures | `python -m src.wall select --add 20`, puis `voices` |
| Nombre de rangs | `?rangs=2` pour moins de visages, plus grands |
| Largeur réelle de l'écran, en mètres | `?largeur=4` dans l'adresse (0,34 par défaut sur un portable) |

## Comment ça marche

```
témoignage ─> indices d'émotion, phrase par phrase ─> expression du visage
          └─> voix + instant de chaque mot ─> sons du français ─> bouche, sous-titres
identifiant ─> traits, âge, coiffure            caméra ou toucher ─> regard, prise de parole
```

Le détail est dans [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Trois partis pris

- **Une seule argile, deux âges.** Aucune couleur de peau. Une moitié du chœur a la trentaine, l'autre 50 à 60 ans. Les traits viennent de l'identifiant du message et de sa voix, jamais de son émotion.
- **Aucun mot réécrit.** L'écran montre le texte d'origine, fautes comprises. Seule la prononciation des abréviations est aidée.
- **L'émotion anime, elle n'étiquette pas.** Les indices viennent d'un lexique, sans validation humaine. Ils ne sont jamais affichés au public.

## Limites connues

- Le filtre de vie privée est automatique : **chaque témoignage doit être relu** avant une présentation publique.
- Les voix sont produites par Edge TTS : le texte des témoignages choisis est envoyé à Microsoft.
- La caméra repère un visage jusqu'à 2,5 m environ (estimation, à mesurer sur place). Ses images ne quittent pas la machine.
- La fluidité n'a pas encore été mesurée sur la machine du mur.

## Le dépôt

| | |
|---|---|
| `wall/` | le mur : page, modules JavaScript, sculpture, bibliothèques |
| `src/wall/` | commande `python -m src.wall` : sculpture, sélection, voix, serveur |
| `src/analysis/`, `src/tts/` | indices d'émotion, texte, prononciation, voix |
| `notebooks/` | préparation du corpus, étude des émotions |
| `tests/` | `python -m pytest` |
| `archive/` | prototypes d'octobre à décembre 2026 |
| [SUIVI.md](SUIVI.md), [PROJET_HISTORIQUE.md](PROJET_HISTORIQUE.md), [docs/PROJECT.md](docs/PROJECT.md) | journal, historique, sujet |

## Équipe

Maxence Guinziemba-Prokop, avec l'encadrement de Dana Diminescu et Mickael Bouhier (Télécom Paris).
Partenaires : HI Paris!, CNRS, Musée national de l'histoire de l'immigration.

Bibliothèques : three.js (MIT), MediaPipe (Apache 2.0), Bricolage Grotesque (OFL). Tête de base : [`mpfb.glb`](https://github.com/met4citizen/TalkingHead/tree/main/avatars) du projet TalkingHead (CC0), à placer dans `data/models/` seulement pour relancer `sculpt`.
