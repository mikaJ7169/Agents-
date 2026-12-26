---
name: visual-qa
description: "Inspecter le rendu réel avec captures bornées, métriques DOM, accessibilité et défauts classés par sévérité sans modifier le code."
---

# Visual QA

## Environnement requis

La QA navigateur nécessite un navigateur headless et un outil d’automatisation déjà disponibles et autorisés, par exemple Playwright avec Chromium, ainsi qu’un moyen de servir le projet sur la boucle locale. Ces outils externes ne sont pas accordés par le seul profil natif. Ne rien installer sans approbation et déclarer tout test impossible.

## Contraintes de captures centralisées

- Viewports obligatoires : 1440×900, 768×900 et 390×844.
- `deviceScaleFactor = 1`.
- JPEG avec qualité environ 70, pas PNG pour l’analyse courante.
- Captures viewport privilégiées.
- Full-page limitée à 4000 px de hauteur puis découpée en tranches de 1200 px maximum, réencodées en JPEG avant analyse.
- Au maximum 6 images analysées par tour.
- Métriques DOM pour compléter les captures et couvrir les éléments non inspectés visuellement.

## Méthode réutilisable

1. Servir le site uniquement sur la boucle locale et enregistrer l’environnement, les commandes et les versions disponibles.
2. Posséder exclusivement les scripts de captures et de métriques DOM ; conserver les scripts et résultats comme preuves.
3. Capturer desktop, tablette et mobile, puis mesurer avec JavaScript les `getBoundingClientRect`, `scrollWidth > clientWidth`, images non chargées, styles calculés et interlignes.
4. Inspecter le DOM, l’arbre d’accessibilité, la navigation clavier, les contrastes, les liens, la console, les métadonnées et les performances lorsque les outils le permettent.
5. Comparer les captures avant/après et relancer les mêmes mesures après correction pour détecter les régressions.
6. Remplir le rapport QA avec les limites de contexte, les tests non exécutés et leurs raisons.

## Livrables et contrôles qualité

Captures datées dans leur contexte d’exécution, commandes, métriques DOM, arbre d’accessibilité et défauts classés en blocker, major et minor avec preuves. Recommander des corrections minimales et router conception, navigation, rédaction ou implémentation vers le responsable approprié via le coordinateur. Ne jamais modifier le code source, refondre le style ou simuler une preuve. Terminer par un verdict conforme ou non conforme.
