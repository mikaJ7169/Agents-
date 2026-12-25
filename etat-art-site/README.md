# etat-art-site

Agent Mistral (Agents SDK) « état de l'art site », spécialisé dans les interfaces, les transitions et les
animations :

1. étudie des références variées (produits tech, systèmes de design, sites UX et studios primés) avec des
   sources citées ;
2. observe le mouvement par des vidéos ou séquences d'images lorsque c'est possible, complétées par le
   CSS/JS, les styles calculés et `document.getAnimations()` ;
3. analyse le site GitHub indiqué (dépôt + branche + chemin) et inventorie ses transitions, durées, courbes,
   états d'entrée/sortie, interruptions et comportements avec mouvement réduit ;
4. présente une direction artistique et un **plan de mouvement** détaillé, puis s'arrête pour obtenir une
   validation explicite — aucune modification, branche, commit, push ou PR avant cette validation ;
5. après validation, implémente des animations cohérentes et interruptibles, avec tokens de durée/courbe,
   entrée et sortie, alternative `prefers-reduced-motion`, attention aux performances et règles anti
   « look IA » ;
6. compare les interactions avant/après sur desktop, tablette et mobile, exécute les vérifications puis
   livre sur une branche dédiée avec une pull request documentée.

L'agent « verification-site » (même dépôt, racine du repo) peut ensuite être lancé séparément pour vérifier
la cohérence visuelle et corriger les défauts d'affichage sur la branche de la PR.

## Prérequis

- Connecteurs `github_app` (connecté) et web search.
- Rôle `cloud_user` pour le sandbox Mistral (egress ouvert : `network=Network.all()`).
- Le serveur de rendu local écoute uniquement sur la boucle locale du sandbox.

## Protection du contexte

Un hook `ToolResultBudgetHook` limite déterministement les résultats avant leur ajout à l'historique :

- au plus 4 images par tour, 120000 caractères base64 par image et 400000 caractères cumulés ;
- les images refusées sont remplacées par une instruction de compression, sans être injectées dans l'historique ;
- les textes et résultats structurés sont tronqués à 12000 caractères, avec un budget de 240000 caractères
  de texte par tour ;
- la compaction automatique démarre à 100000 tokens et chaque tour est limité à 60 itérations ;
- les consignes demandent un point d'étape après 40 appels d'outils et l'utilisation de planches contact
  compressées pour les séquences animées.

## Développement local

Depuis ce dossier :

```bash
uv run agents info
uv run python -m unittest test_context_budget.py -v
uv run python test_agent.py
uv run agents chat
```

## Déploiement

```bash
# depuis la racine du dépôt Agents-
uv run agents deploy etat-art-site
```
