# verification site

Agent Mistral (Agents SDK) qui vérifie un site web produit dans un dépôt GitHub :

1. lit le code du site via le connecteur `github_app` ;
2. le sert localement dans son sandbox Mistral et en fait des captures d'écran
   (1440px / 768px / 390px) analysées visuellement, complétées d'une analyse statique du HTML/CSS ;
3. corrige les défauts trouvés (enchevêtrements, mise en page, lisibilité, interligne,
   cohérence textes/images/documents) ;
4. re-rend le site pour vérifier l'absence de régression ;
5. pousse les correctifs sur une branche dédiée et ouvre une pull request.

## Prérequis

- Connecteur `github_app` connecté (lecture du dépôt, création de branche/PR).
- Rôle `cloud_user` sur le workspace pour le sandbox Mistral.
- Dépôt GitHub hébergeant ce projet pour le déploiement managé (`agents deploy`).

## Développement local

```bash
uv run agents info          # inspecter l'agent
uv run agents chat          # discuter avec l'agent en local
uv run python test_agent.py # test sans modèle (scripted)
```
