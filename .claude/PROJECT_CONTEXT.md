# CONTEXTE : A FACE TO A MESSAGE

Un chœur de bustes d'argile dit de vrais témoignages d'accueil (corpus Singa, 8 707 messages).
Cibles : portable 16:9 et mur tactile de 4 m x 1,15 m. Hors ligne, sauf la génération des voix.

**À lire** : `README.md` (commandes), `docs/ARCHITECTURE.md` (fonctionnement, pièges).

## Décisions prises avec Maxence (30 décembre 2026)
- Direction visuelle : sculpturale, une seule argile, pas de couleur de peau.
- Expérience : mur vivant, les visages se renouvellent.
- Visages : deux âges à parts égales (trentaine, 50-60 ans), presque symétriques, regard qui suit nettement le visiteur, grain de peau.
- Il aime les voix et la présentation : ne pas les changer sans demander.
- Voix : Edge TTS, malgré l'envoi du texte à Microsoft.
- Écrans : portable et mur.

## Règles
- L'identité d'un visage dépend de l'identifiant et de la voix, jamais de l'émotion.
- Le texte affiché est celui d'origine. Aucune correction automatique.
- Les dimensions émotionnelles ne sont pas montrées au public (sauf diagnostic, touche `d`).
- Prosodie : +/-10 Hz et +/-15 % au maximum, texte envoyé en un seul appel.
- Pas de `eyeWide`, pas de sourire sur tristesse, urgence ou indignation.
- `wall/content/` et `data/wall/` contiennent des témoignages : jamais dans git.
- Ne pas assouplir la CSP de `wall/index.html`.

## À faire
- Relire les 100 témoignages de `data/wall/selection.csv`.
- Mesurer la fluidité et la portée de la caméra sur la machine du mur.
- Valider les émotions sur un échantillon annoté à la main.
- Depot GitHub public : verifier qu'aucun temoignage ne part (sorties de notebook comprises).
