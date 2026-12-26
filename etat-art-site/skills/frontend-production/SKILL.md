---
name: frontend-production
description: "Implémenter après validation un frontend sémantique, responsive, accessible et testé dans une zone de fichiers assignée."
---

# Frontend production

## Méthode réutilisable

1. Lire direction artistique validée, contenus, wireframes et périmètre autorisé.
2. Convertir les design tokens en styles réutilisables et construire les composants responsives.
3. Utiliser HTML sémantique, landmarks, hiérarchie de titres et navigation clavier complète.
4. Implémenter hover, focus, disabled, loading, empty et error lorsque applicables.
5. Ajouter dark mode, lazy loading, skeletons et transitions seulement s’ils sont prévus.
6. Exécuter les tests et contrôles disponibles et autorisés, puis documenter commandes et résultats réels.

## Livrables

Composants et styles dans `.web-studio/work/frontend/`, tokens consommés, tests, liste des fichiers modifiés, dépendances déjà autorisées et limites restantes. Le coordinateur intègre ces fichiers dans le site.

## Contrôles qualité

Vérifier mobile, tablette et desktop, focus visibles, noms accessibles, contrastes, absence de débordement et préservation des contenus et fonctionnalités. `frontend_write` et `frontend_edit` sont automatiques mais refusent techniquement tout chemin hors de la zone. Les outils génériques `file_system` sont refusés. `frontend_bash` demande une approbation et ne constitue pas un confinement shell : chaque commande doit être relue car elle peut avoir des effets de bord. Ne jamais déployer, publier ou simuler un test.
