# Guide : Ajouter des avatars GLB distincts

## Principe

Le mur 3D utilise par défaut un seul modèle FaceCap (52 blendshapes ARKit) cloné 8 fois avec des couleurs de peau/yeux différentes. Pour avoir des visages vraiment distincts (avec cheveux, morphologies différentes), on peut fournir un GLB par émotion.

**Prérequis** : chaque GLB doit contenir les **52 morph targets ARKit** pour que le lip sync et les expressions fonctionnent.

---

## Sources de modèles compatibles

| Source | ARKit blendshapes ? | Gratuit ? | Notes |
|--------|---------------------|-----------|-------|
| **Avaturn** (avaturn.me) | Oui | Essai gratuit, puis payant | Meilleure option clé-en-main |
| **MakeHuman + Blender** | Manuel | Oui | Nécessite transfert de blendshapes |
| **VRoid Studio** | Via conversion | Oui | Export VRM → Blender → GLB |
| **Reallusion Character Creator** | Oui | Payant (~200$) | Export direct GLB+ARKit |

> **Ready Player Me** (readyplayer.me) a fermé en janvier 2026 (racheté par Netflix).

---

## Étapes

### 1. Créer ou obtenir 8 modèles GLB

Chaque modèle doit être un **buste** (half-body) avec les morph targets ARKit.

| Fichier | Émotion | Genre (voix) | Teint suggéré |
|---------|---------|--------------|---------------|
| `solidarite.glb` | Solidarité | F (Vivienne) | Peau foncée |
| `empathie.glb` | Empathie | F (Vivienne) | Peau claire |
| `urgence.glb` | Urgence | M (Henri) | Peau très foncée |
| `chaleur.glb` | Chaleur | F (Vivienne) | Peau dorée |
| `tristesse.glb` | Tristesse | F (Denise) | Peau claire dorée |
| `espoir.glb` | Espoir | F (Vivienne) | Peau mate |
| `determination.glb` | Détermination | F (Denise) | Peau brun foncé |
| `indignation.glb` | Indignation | M (Henri) | Peau brun moyen |

### 2. Placer les fichiers

```
data/models/avatars/
├── solidarite.glb
├── empathie.glb
├── urgence.glb
├── chaleur.glb
├── tristesse.glb
├── espoir.glb
├── determination.glb
└── indignation.glb
```

### 3. Valider

```bash
python scripts/validate_avatar_glb.py
```

Chaque fichier doit afficher `Prêt pour le mur 3D`. Si un modèle n'a pas les blendshapes ARKit, le lip sync ne fonctionnera pas dessus.

### 4. Régénérer

```bash
python scripts/build_wall_3d.py
```

Le script détecte automatiquement les modèles dans `data/models/avatars/` et les embarque dans le HTML. Chaque émotion sans modèle dédié utilise le FaceCap par défaut.

---

## FAQ

**Les morph targets ne sont pas détectés ?**
Le modèle a été exporté sans blendshapes ARKit. Selon la source, il faut activer l'option à l'export (Avaturn : cocher "ARKit", Blender : inclure les shape keys).

**Le HTML est trop lourd ?**
8 GLB de ~2 MB = ~21 MB de HTML (base64). Acceptable en local. Pour le web, utiliser un serveur et charger les GLB séparément.

**Puis-je n'ajouter que certains modèles ?**
Oui. Seules les émotions avec un fichier GLB correspondant utiliseront le modèle dédié. Les autres restent sur FaceCap.
