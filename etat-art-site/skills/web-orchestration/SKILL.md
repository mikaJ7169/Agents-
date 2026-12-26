---
name: web-orchestration
description: "Coordonner le directeur web et six spécialistes SDK, les preuves, les approbations, l’intégration et la livraison conditionnelle d’un site professionnel."
---

# Web orchestration

## Méthode réutilisable

1. Lire le brief approuvé, les instructions du projet et le périmètre de refonte.
2. Constituer un dossier de preuves avec les URL réellement consultées, les constats, les captures disponibles et les limites d’accès.
3. Déléguer avec un brief complet, des zones disjointes et des critères mesurables.
4. Attendre le choix humain parmi exactement trois directions avant toute modification du site.
5. Intégrer, faire inspecter le rendu réel, router les défauts vers leur responsable unique et limiter le processus à trois boucles.
6. Produire le rapport final avec sources, écarts, changements, preuves avant/après et tests non exécutés.

La recherche web et GitHub sont réservées au coordinateur. Les sous-agents SDK n’héritent d’aucun connecteur et ne peuvent pas en demander un. Ne jamais simuler un accès indisponible.

## Livrables

Briefs de délégation, dossier de preuves, décision artistique, journal d’intégration, rapport QA consolidé et rapport final. Chaque livrable indique sources, preuves et limites.

## Contrôles qualité

Vérifier les fichiers réels, l’unicité des responsabilités, le contenu réel, les design tokens, les états de composants, l’accessibilité, les assets et les preuves QA. Refuser les résultats incomplets ou simulés.

## Logique GitHub héritée, désactivée par défaut

La source initiale utilisait des branches `etat-art-site/<branche-origine>`, des checkpoints après chaque phase, une reprise depuis la branche ou la PR existante, des lots de pages et des opérations idempotentes. Cette logique n’est déclenchée qu’après une approbation humaine explicite pour une opération précise :

- réutiliser une branche ou une PR existante au lieu d’en créer un doublon et ne jamais modifier directement la branche par défaut ;
- créer des checkpoints approuvés après chaque phase et reprendre depuis le dernier commit connu ;
- traiter les fichiers par lots raisonnables et vérifier l’état distant avant toute opération répétée ;
- mettre à jour la PR existante avec sources, écarts, changements et preuves avant/après.

La politique SDK applique une autonomie contrôlée : lectures bornées, recherche, lectures GitHub autorisées, skills, délégation et écritures dans les zones de travail sont automatiques. Les commandes shell, intégrations dans le site source, `full_page`, écritures GitHub et opérations inconnues demandent un accord. Les outils génériques `file_system` sont refusés. Aucun push, pull request, déploiement ou publication n’est auto-approuvé.

## Sécurité commune

Serveur local sur la boucle locale uniquement, aucune exposition publique ni tunnel, sites externes en lecture seule, aucun secret copié ou divulgué. Les outils personnalisés et la politique d’approbation constituent les contraintes techniques ; le frontmatter des skills n’en est pas une.
