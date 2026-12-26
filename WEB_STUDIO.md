# Web Studio — configuration native et pilote SDK

## Pilote SDK Agents pour le navigateur

Le pilote approuvé dans [`etat-art-site/`](etat-art-site/) transforme le déploiement géré existant `etat-art-site` en **Web Director** avec six sous-agents Agents SDK. Il conserve le nom technique du déploiement, limite les connecteurs au coordinateur et documente la procédure navigateur, les approbations et les tests dans [son README](etat-art-site/README.md). L’agent indépendant `verification-site` reste inchangé.

La révision **Autonomie contrôlée** automatise les lectures bornées, la recherche, la délégation et les écritures dans les zones de travail. Elle conserve un accord pour le shell, l’intégration au site source, le choix artistique, `full_page` et toute publication. Les outils génériques `file_system` sont refusés, les images ne sont pas injectées dans l’historique et les lectures/sorties sont bornées pour éviter les `session_failed` par saturation. Une session ayant atteint une limite de plateforme doit être remplacée par une nouvelle session.

La configuration native `.vibe` ci-dessous est préservée pour les environnements Vibe compatibles. Elle ne doit pas être confondue avec le pilote SDK : dans la session Vibe Code Web inspectée, l’outil native `task` n’était pas exposé.

## Configuration native Vibe Code

Cette configuration ajoute une équipe de sept agents native à Vibe Code pour créer des sites web professionnels. Elle n’utilise pas le SDK Python Studio Agents et ne crée aucun plugin expérimental. Le fichier projet `.vibe/config.toml` sélectionne `web-director` et la politique `ask` uniquement pour ce projet ; aucune configuration utilisateur globale, aucun modèle et aucun fournisseur n’est modifié.

## Compatibilité vérifiée avec Vibe Code 2.9.4

Les clés ont été vérifiées dans le code installé de Vibe Code 2.9.4 : `agent_type`, `display_name`, `description`, `system_prompt_id`, `enabled_skills`, `enabled_tools` et `[tools.<outil>].permission` sont supportés. Les profils projet sont découverts dans `.vibe/agents`, les prompts dans `.vibe/prompts` et les skills dans `.vibe/skills` lorsque le dossier est approuvé.

L’outil de modification natif de cette version est `search_replace`, et non `edit`. Il remplace donc `edit` dans les profils et reçoit `permission = "ask"` partout où une modification est autorisée. Les versions récentes de Vibe migrent automatiquement l’ancien nom `search_replace` vers `edit`. Aucun `active_model` n’est défini : les sous-agents héritent du modèle de session. Aucune clé de connecteur, de fournisseur ou de modèle n’est ajoutée.

Pour les interfaces qui ne proposent pas de sélecteur d’agent, `.vibe/config.toml` contient `default_agent = "web-director"` et `default_approval_policy = "ask"`. Une nouvelle session du projet doit ainsi démarrer directement avec le coordinateur et demander les approbations requises.

## Architecture des sept agents

| Agent | Type | Responsabilité unique | Skill |
| --- | --- | --- | --- |
| `web-director` | Agent principal | Briefs, preuves, délégation, arbitrage, intégration, rapport final et livraison distante approuvée | `web-orchestration` |
| `ux-strategist` | Sous-agent | Audience, arborescence, parcours, navigation, wireframes et écarts fonctionnels | `ux-strategy` |
| `art-director` | Sous-agent | Trois concepts, identité visuelle, design tokens et règles anti « look IA » | `art-direction` |
| `content-seo` | Sous-agent | Textes réels, microcopy, correction éditoriale, métadonnées et Open Graph | `content-seo` |
| `frontend-engineer` | Sous-agent | Composants responsives, HTML sémantique, accessibilité, états et tests frontend | `frontend-production` |
| `motion-assets` | Sous-agent | Assets optimisés, micro-interactions, performance perçue et reduced motion | `motion-assets` |
| `qa-reviewer` | Sous-agent | Captures, métriques DOM, accessibilité, défauts prouvés et verdict QA | `visual-qa` |

La matrice `.vibe/web-studio/COMPETENCY_MATRIX.md` détaille les 34 compétences extraites de la version historique de `etat-art-site/README.md` et `etat-art-site/main.py` antérieure à la migration SDK (commit `bc203dc`). Chaque compétence a un seul responsable. Les autres agents peuvent contribuer sans recevoir la même responsabilité.

## Dépendances entre les tâches

1. Le coordinateur lit le brief approuvé, les instructions et les preuves disponibles.
2. `ux-strategist` et `content-seo` travaillent en parallèle.
3. `art-director` utilise leurs résultats et le dossier de preuves pour proposer trois directions réellement différentes.
4. L’utilisateur choisit une direction ; aucun développement ne précède ce choix.
5. `frontend-engineer` et `motion-assets` travaillent dans des zones de fichiers distinctes à partir du système validé.
6. `web-director` intègre les fichiers et résout les conflits.
7. `qa-reviewer` inspecte le rendu réel et retourne des défauts classés avec preuves.
8. Le coordinateur route chaque correction : conception vers `art-director`, navigation vers `ux-strategist`, rédaction vers `content-seo`, implémentation vers `frontend-engineer` ou `motion-assets`.
9. Une nouvelle inspection suit chaque correction. Après trois boucles, le coordinateur s’arrête et expose les blocages.
10. Toute publication ou livraison distante exige une approbation humaine explicite distincte.

## Permissions et limites des sous-agents

Les permissions ci-dessous sont les vraies frontières configurées dans les TOML. Le champ `allowed-tools` des skills n’est pas utilisé comme mécanisme de sécurité.

| Profil | Outils activés | Approbation |
| --- | --- | --- |
| `web-director` | Lecture, recherche intégrée, `task`, `skill`, `bash`, `search_replace`, `write_file`, questions et suivi | `ask` pour `bash`, `search_replace` et `write_file` |
| `ux-strategist` | `read_file`, `skill` | Lecture et skill seulement ; aucun bash ni outil d’écriture |
| `art-director` | `read_file`, `skill` | Lecture et skill seulement ; aucun développement |
| `content-seo` | `read_file`, `skill` | Lecture et skill seulement ; aucun outil d’écriture |
| `frontend-engineer` | `read_file`, `skill`, `search_replace`, `write_file`, `bash` | `ask` pour les trois outils de modification ou d’exécution |
| `motion-assets` | `read_file`, `skill`, `search_replace`, `write_file`, `bash` | `ask` pour les trois outils de modification ou d’exécution |
| `qa-reviewer` | `read_file`, `skill`, `bash` | `ask` pour bash ; aucun `search_replace` ni `write_file` |

Aucun sous-agent ne reçoit d’outil MCP, de connecteur, de plugin, de recherche web ou de GitHub. Les sous-agents retournent du texte au parent et ne posent pas de questions directement à l’utilisateur. Une compétence nécessitant un accès externe reste au coordinateur ou nécessite une migration explicite vers le SDK Agents ; aucun accès n’est simulé.

## Dossier projet approuvé et nouvelle session

Exécuter Vibe depuis la racine du projet contenant `.vibe` et approuver ce dossier dans la boîte de dialogue de confiance. Sans approbation du dossier, Vibe ne charge pas ses agents, prompts ou skills projet et affiche notamment `<no prompt dirs>`. Cette approbation locale est obligatoire et ne peut pas être incluse dans un téléchargement GitHub. L’option `--trust` ne vaut que pour l’invocation courante et ne modifie pas la base globale des dossiers approuvés.

Les fichiers créés ne sont pas nécessairement chargés dans une session déjà ouverte. Ouvrir une nouvelle session depuis la racine approuvée. Grâce à `.vibe/config.toml`, les interfaces compatibles sélectionnent automatiquement `web-director` ; sinon, le sélectionner dans le sélecteur d’agents. Les six profils `subagent` sont invoqués par l’outil `task` du parent et ne sont pas sélectionnables directement avec `--agent`. La délégation réelle reste à tester dans cette nouvelle session.

## Commandes de lancement

Commande demandée :

```bash
vibe --agent web-director --approval-policy ask
```

**Limites de version :** Vibe Code 2.9.4 refuse `--approval-policy` comme argument inconnu. Les permissions `ask` sont donc déjà portées par les profils. La commande supportée après approbation du dossier est :

```bash
vibe --agent web-director
```

Pour n’approuver le dossier que pour cette invocation :

```bash
vibe --trust --agent web-director
```

## Outils navigateur nécessaires à la QA

La QA du rendu réel nécessite un navigateur headless et un outil d’automatisation déjà installés et autorisés, par exemple Playwright avec Chromium, ainsi qu’un serveur limité à `127.0.0.1` ou `::1`. Le profil QA peut exécuter bash après approbation, mais ne peut pas modifier les sources avec les outils d’écriture.

Dans l’environnement inspecté, Chromium, Chrome, Firefox, Playwright, Selenium et Puppeteer sont absents. Aucune installation n’a été effectuée. Tant qu’un navigateur et son pilote ne sont pas fournis et approuvés, la QA doit consigner les captures, l’arbre d’accessibilité et les tests navigateur comme non exécutés. Les contraintes de captures et de contexte sont centralisées dans `.vibe/skills/visual-qa/SKILL.md`.

## Sécurité et livraison distante

- Serveur local sur la boucle locale uniquement ; aucune exposition publique, y compris par tunnel ou relais.
- Sites externes consultés en lecture seule.
- Aucun secret copié, affiché, commité ou divulgué.
- Aucune installation sans approbation.
- Aucune publication, création de PR, poussée ou déploiement sans approbation humaine explicite.
- Les branches dédiées, checkpoints, reprises après interruption, traitement par lots et opérations idempotentes sont documentés dans `web-orchestration` mais désactivés par défaut dans les profils natifs.

## Validation

Aucune commande officielle de validation de configuration n’a été trouvée dans le CLI Vibe Code 2.9.4 ; aucune n’est inventée. Le script projet utilise uniquement la bibliothèque standard Python et `tomllib` :

```bash
python -m py_compile scripts/validate_web_studio.py
python scripts/validate_web_studio.py
```

Il contrôle les sept profils, les champs et outils, les permissions, les prompts, les skills et leur frontmatter, le fichier de démarrage `.vibe/config.toml`, les secrets, l’absence de `main.toml`, les 34 responsabilités, les connecteurs interdits, la publication automatique et la centralisation des règles. Un chargement des TOML avec les classes internes de Vibe peut compléter ce contrôle, sans constituer une commande officielle ni un test de délégation.

Résultats réels obtenus dans l’environnement de création :

- `python -m py_compile scripts/validate_web_studio.py` : réussi.
- `python scripts/validate_web_studio.py` : `VALIDATION OK` pour les 7 profils, les 7 prompts, les 7 skills, les 34 compétences et le démarrage `web-director` avec `ask`.
- Chargement avec les classes internes de Vibe Code 2.9.4 et `.vibe/config.toml`, dans un `VIBE_HOME` temporaire et avec approbation du projet limitée à la session de test : agent principal, six sous-agents projet et sept skills découverts ; prompts résolus et modèle de session hérité.
- Aucun appel modèle, aucune délégation `task` et aucune QA navigateur n’ont été exécutés pendant ces contrôles.
- La vérification syntaxique de la commande avec `--approval-policy ask` échoue bien avec `unrecognized arguments` sur Vibe Code 2.9.4 ; utiliser la commande compatible documentée ci-dessus.

## Fichiers créés

- `.vibe/config.toml` : démarrage automatique de `web-director` avec la politique `ask` pour le projet.
- `.vibe/agents/` : `web-director.toml`, `ux-strategist.toml`, `art-director.toml`, `content-seo.toml`, `frontend-engineer.toml`, `motion-assets.toml`, `qa-reviewer.toml`.
- `.vibe/prompts/` : les sept fichiers Markdown portant les mêmes identifiants.
- `.vibe/skills/` : `web-orchestration/SKILL.md`, `ux-strategy/SKILL.md`, `art-direction/SKILL.md`, `content-seo/SKILL.md`, `frontend-production/SKILL.md`, `motion-assets/SKILL.md`, `visual-qa/SKILL.md`.
- `.vibe/web-studio/` : `brief.template.md`, `creative-direction.template.md`, `qa-report.template.md`, `final-report.template.md`, `COMPETENCY_MATRIX.md`.
- `scripts/validate_web_studio.py` et `WEB_STUDIO.md`.

Aucune collision de fichier n’a été rencontrée et aucun fichier existant n’a été écrasé. Le template `final-report.template.md` est ajouté pour satisfaire l’exigence de rapport final avec sources, écarts, changements et preuves avant/après.

## Outils externes manquants et tests restant à effectuer

- Fournir et approuver un navigateur headless avec son outil d’automatisation pour exécuter la QA réelle.
- Ouvrir une nouvelle session dans le dossier approuvé et vérifier la découverte de `web-director` et des six sous-agents.
- Tester une délégation `task` réelle, les approbations `ask`, le travail parallèle et le retour texte des sous-agents.
- Faire choisir une direction artistique par un utilisateur, puis tester l’implémentation dans des zones disjointes.
- Exécuter les captures, métriques DOM, tests clavier, contrastes, console et performances sur un site réel, puis les preuves avant/après.
- Tester les reprises GitHub et l’idempotence uniquement après approbation explicite d’opérations distantes précises.
