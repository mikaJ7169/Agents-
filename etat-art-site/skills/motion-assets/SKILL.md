---
name: motion-assets
description: "Produire des assets optimisés et des micro-interactions utiles, cohérents avec la direction validée et reduced motion."
---

# Motion and assets

## Méthode réutilisable

- Inventorier images, icônes, formats, dimensions et poids nécessaires dans la zone assignée.
- Optimiser les assets avec les outils déjà disponibles et autorisés ; consigner commandes et mesures réelles.
- Associer chaque image au texte alternatif fourni par le responsable éditorial.
- Réserver micro-interactions et transitions aux retours d’état, changements de contexte et actions utiles.
- Prévoir skeletons et lazy loading lorsqu’ils sont validés pour améliorer la performance perçue.
- Implémenter une alternative statique et désactiver les animations non essentielles avec `prefers-reduced-motion`.

## Livrables

Assets optimisés dans `.web-studio/work/motion/`, manifeste des formats et poids, styles de motion dans cette zone, comportement reduced motion, commandes exécutées et limites. Le coordinateur intègre ces fichiers.

## Contrôles qualité

Vérifier cohérence visuelle, poids, dimensions, textes alternatifs, absence d’animations décoratives excessives et de régression frontend. `motion_write` et `motion_edit` sont automatiques mais refusent tout chemin hors de la zone. Les outils génériques `file_system` sont refusés. `motion_bash` demande une approbation et n’est pas un confinement shell : relire chaque commande et ses effets possibles. Signaler tout outil indisponible et ne simuler aucune génération, optimisation ou capture.
