---
name: visual-qa
description: "Inspecter le rendu réel avec captures bornées, métriques DOM, accessibilité et défauts classés sans modifier le code."
---

# Visual QA

## Environnement requis

La QA navigateur nécessite Playwright avec Chromium déjà disponible et autorisé, ainsi qu’un serveur du projet démarré par le coordinateur sur la boucle locale. Le pilote n’installe aucun navigateur ni dépendance. Si ces outils manquent, `qa_run` retourne « non exécuté » avec la raison.

## Contraintes de captures centralisées

- Viewports obligatoires : 1440×900, 768×900 et 390×844.
- `deviceScaleFactor = 1`.
- JPEG qualité 70, pas PNG pour l’analyse courante.
- Captures viewport privilégiées.
- Full-page limité à 4000 px de hauteur puis découpé en tranches de 1200 px maximum, en JPEG.
- Au maximum 6 images analysées par tour.
- Métriques DOM pour compléter les captures et couvrir les éléments non inspectés visuellement.

## Méthode réutilisable

1. Enregistrer environnement, URL locale, commandes et versions réellement disponibles.
2. Utiliser exclusivement `qa_run`, qui écrit le script fixe et les preuves seulement dans `.web-studio/qa/`.
3. Capturer desktop, tablette et mobile, puis exploiter les mesures `getBoundingClientRect`, `scrollWidth`, images, styles calculés et interlignes fournies.
4. Inspecter DOM, arbre d’accessibilité, navigation clavier, contrastes, liens, console, métadonnées et performances lorsque le manifeste les contient.
5. Comparer les captures avant/après et relancer les mêmes mesures après correction.
6. Remplir le rapport QA avec limites de contexte, analyse d’images non disponible le cas échéant, tests non exécutés et raisons.

## Livrables et contrôles qualité

Captures et manifeste dans `.web-studio/qa/`, commandes, métriques DOM, arbre d’accessibilité et défauts classés blocker, major et minor avec preuves. Recommander des corrections minimales et router conception, navigation, rédaction ou implémentation vers le responsable approprié via le coordinateur. `qa_run` est automatique pour les captures viewport ; `full_page=true` demande une approbation. Les outils génériques `file_system` sont refusés et aucune image n’est injectée dans l’historique : utiliser les chemins et métriques. Ne jamais modifier le code source, refondre le style ou simuler une preuve. Terminer par un verdict conforme, non conforme ou non exécuté.
