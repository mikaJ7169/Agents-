# etat-art-site

Agent Mistral (Agents SDK) « état de l'art site » :

1. étudie de grands sites web connus (choisis par l'agent, avec sources citées) et en extrait
   les méthodes d'affichage/navigation éprouvées ;
2. analyse le site GitHub indiqué (dépôt + branche + chemin) et liste les écarts ;
3. applique une **refonte visuelle en profondeur** (autorisée) en suivant des règles
   anti « look IA » ;
4. livre le tout sur une branche dédiée + pull request avec le rapport complet.

L'agent « verification-site » (même dépôt, racine du repo) vérifie ensuite la cohérence
visuelle et corrige les défauts d'affichage sur la branche de la PR.

## Prérequis

- Connecteurs `github_app` (connecté) et web search.
- Rôle `cloud_user` pour le sandbox Mistral (egress ouvert : `network=Network.all()`).

## Développement local

```bash
uv run agents info
uv run agents chat
```

## Déploiement

```bash
# depuis la racine du dépôt Agents-
uv run agents deploy etat-art-site
```
