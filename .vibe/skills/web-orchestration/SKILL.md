---
name: web-orchestration
description: "Coordonner les sept agents, les preuves, les validations humaines, l’intégration et la livraison conditionnelle d’un site web professionnel."
---

# Web orchestration

## Méthode réutilisable

1. Lire le brief approuvé, les instructions du projet et la matrice de compétences.
2. Constituer un dossier de preuves avec les URL réellement consultées, les constats, les captures disponibles et les limites d’accès.
3. Déléguer avec un brief complet, des zones de fichiers disjointes et des critères d’acceptation mesurables.
4. Attendre le choix humain parmi trois directions artistiques avant le développement.
5. Intégrer, faire inspecter le rendu réel, router les défauts vers leur responsable unique et limiter le processus à trois boucles de correction.
6. Produire le rapport final avec sources, écarts, changements, preuves avant/après et tests non exécutés.

La recherche web et l’ouverture de références utilisent uniquement les outils intégrés du coordinateur lorsqu’ils sont disponibles. Aucun accès web, GitHub, MCP ou connecteur n’est attribué aux sous-agents natifs. Une compétence qui exigerait un tel accès chez un sous-agent doit rester au coordinateur ou faire l’objet d’une migration explicite vers le SDK Agents ; il ne faut jamais simuler cet accès.

## Livrables

Briefs de délégation, dossier de preuves, décision de direction artistique, journal d’intégration, rapport QA consolidé et rapport final. Chaque livrable indique ses sources, ses preuves et ses limites.

## Contrôles qualité

Vérifier les fichiers réellement produits, l’unicité des responsabilités, la présence de contenu réel, le système de design, les états de composants, l’accessibilité, les assets optimisés et les preuves QA. Refuser les résultats incomplets ou simulés.

## Logique GitHub héritée, désactivée par défaut

La source `etat-art-site` utilisait des branches dédiées de la forme `etat-art-site/<branche-origine>`, des checkpoints après chaque phase, une reprise depuis la branche ou la PR existante, un traitement par lots de pages et des opérations idempotentes. Cette logique est documentée ici mais **désactivée par défaut dans la configuration native** : aucun TOML ne configure de publication, de déploiement ou de livraison distante automatique.

Après approbation humaine explicite pour une opération précise, le coordinateur peut uniquement :

- réutiliser une branche dédiée existante au lieu d’en créer un doublon et ne jamais modifier directement la branche par défaut ;
- créer des checkpoints locaux ou distants approuvés après chaque phase afin de limiter les pertes après interruption ;
- reprendre depuis le dernier commit et la PR existante plutôt que recommencer ;
- traiter les fichiers par lots raisonnables et vérifier l’état distant avant chaque opération répétée ;
- mettre à jour la PR existante avec sources, écarts, changements et preuves avant/après.

## Sécurité commune

Serveur local sur la boucle locale uniquement, aucune exposition publique, sites externes en lecture seule, aucun secret copié ou divulgué. Aucune publication, création de pull request, installation ou déploiement sans approbation explicite. Les permissions `ask` des profils natifs demeurent la frontière de sécurité ; le frontmatter `allowed-tools` des skills ne constitue pas une contrainte de sécurité.
