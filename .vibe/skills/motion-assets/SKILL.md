---
name: motion-assets
description: "Produire des assets optimisés et des micro-interactions utiles, cohérents avec la direction validée et le reduced motion."
---

# Motion and assets

## Méthode réutilisable

- Inventorier les images, icônes, formats, dimensions et poids nécessaires dans la zone assignée.
- Optimiser les assets avec les outils déjà disponibles et autorisés ; consigner les commandes et mesures réelles.
- Associer chaque image au texte alternatif fourni par le responsable éditorial.
- Réserver les micro-interactions et transitions aux retours d’état, aux changements de contexte et aux actions utiles.
- Prévoir les skeletons et le lazy loading lorsqu’ils sont validés pour améliorer la performance perçue.
- Implémenter une alternative statique et désactiver les animations non essentielles avec `prefers-reduced-motion`.

## Livrables

Assets optimisés, manifeste des formats et poids, styles de motion dans la zone autorisée, comportement reduced motion, commandes exécutées et limites.

## Contrôles qualité

Vérifier la cohérence visuelle, les poids, les dimensions, les textes alternatifs, l’absence d’animations décoratives excessives et l’absence de régression frontend. Signaler explicitement tout outil de génération, d’optimisation ou de capture indisponible. Ne simuler aucune génération, optimisation ou capture et ne rien déployer.
