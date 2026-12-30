# A FACE TO A MESSAGE — Instructions Claude

## Projet
Transformer 20 000 temoignages de solidarite en avatars emotionnels 3D interactifs.
Installation : Mur 4m x 1.15m au Musee de l'immigration.

**Pipeline** : TEXTE -> EMOTIONS -> VOIX -> VISAGE ANIME -> INTERACTION VISITEUR

---

## Context a lire en debut de session

**OBLIGATOIRE** : Lire `.claude/PROJECT_CONTEXT.md` pour :
- Decisions prises, regles a respecter, reste a faire
- Liens vers README.md et docs/ARCHITECTURE.md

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

## Le mur

- Code : `src/wall/` (Python) et `wall/` (navigateur). Anciens prototypes : `archive/`.
- Lancer : `python -m src.wall serve`. Tester : `python -m pytest`.
- Regles et pieges : `.claude/PROJECT_CONTEXT.md` et `docs/ARCHITECTURE.md`.

---

## Fichiers cles

| Fichier | Role | Frequence mise a jour |
|---------|------|----------------------|
| `PROJET_HISTORIQUE.md` | Historique projet | **Avant chaque commit** |
| `SUIVI.md` | Journal detaille | Quotidien |
| `README.md` | Vue d'ensemble | Rarement |
| `.claude/PROJECT_CONTEXT.md` | Context de session | Apres grosse feature |

---

*Instructions mises a jour le 30 decembre 2026*
