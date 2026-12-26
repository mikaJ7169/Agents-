# Web Director — pilote Agents SDK

Ce projet transforme l’agent géré existant `etat-art-site` en coordinateur fonctionnel **Web Director**, avec six sous-agents Agents SDK. Le nom technique `etat-art-site` est conservé afin de mettre à jour le déploiement existant au lieu d’en créer un second. L’agent indépendant `verification-site`, à la racine du dépôt, n’est pas modifié.

Aucun App, workflow, schedule, trigger, secret ou plugin expérimental n’est ajouté.

## Architecture

| Agent | Responsabilité | Outils métier |
| --- | --- | --- |
| `web-director` (`etat-art-site`) | Recherche sourcée, briefs, arbitrage, intégration, rapport final et livraison approuvée | `director_read`, `director_write`, `director_edit`, `director_bash`, `github_app`, Web Search |
| `ux-strategist` | Audience, arborescence, parcours, wireframes et critères UX | `read_project_file`, skill `ux-strategy` |
| `art-director` | Exactement trois concepts puis design tokens après choix humain | `read_project_file`, skill `art-direction` |
| `content-seo` | Textes réels, microcopy, alternatives et métadonnées | `read_project_file`, skill `content-seo` |
| `frontend-engineer` | Composants responsives, sémantiques et accessibles | Lecture, `frontend_write`, `frontend_edit`, `frontend_bash`, skill `frontend-production` |
| `motion-assets` | Assets optimisés, micro-interactions et reduced motion | Lecture, `motion_write`, `motion_edit`, `motion_bash`, skill `motion-assets` |
| `qa-reviewer` | Captures, métriques DOM, accessibilité et verdict probant | Lecture, `qa_run`, skill `visual-qa` |

Les sous-agents héritent du modèle de session. Ils ont explicitement `connectors=[]`, `mcps={}`, `sandbox_access="files"`, aucun sous-agent propre et aucun appel d’outil programmatique. Ce niveau rend le sandbox exécutable accessible à leurs outils métier dans le déploiement géré. Les outils génériques `file_system` sont refusés par la politique pour le coordinateur comme pour les sous-agents : seules les lectures bornées et les outils métier contrôlés sont utilisables. Le coordinateur ne peut déléguer qu’à ces six noms : un garde-fou refuse les sous-agents génériques.

## Déroulement obligatoire

1. Lire le brief, le dépôt, la branche, le chemin du site et le périmètre approuvé.
2. Effectuer la recherche web avec les outils du coordinateur et citer les URL réellement ouvertes.
3. Déléguer UX et contenu en parallèle, puis demander exactement trois directions artistiques différentes.
4. Présenter les trois directions et attendre le choix explicite. Avant ce choix, aucun outil d’écriture n’est utilisé.
5. Déléguer le frontend et les assets dans leurs zones séparées.
6. Intégrer les fichiers soi-même, puis faire inspecter le rendu réel par la QA.
7. Router chaque défaut vers son responsable unique et recommencer l’inspection, avec trois boucles de correction maximum.
8. Fournir sources, écarts, changements, preuves avant/après, tests non exécutés et blocages.

## Zones et approbations

| Zone | Écriture autorisée |
| --- | --- |
| `.web-studio/work/frontend/` | `frontend_write` et `frontend_edit` uniquement |
| `.web-studio/work/motion/` | `motion_write` et `motion_edit` uniquement |
| `.web-studio/qa/` | Script fixe et preuves produits par `qa_run` uniquement |

Les écritures sont atomiques et idempotentes. Les chemins parents, les fichiers Git, les fichiers de secrets probables et les contenus contenant un secret probable sont refusés.

La politique applique une **autonomie contrôlée** avec `ask` par défaut pour toute action non classée :

- **Automatiques** : lectures texte bornées, recherche et ouverture web, lectures GitHub explicitement listées, skills, délégation, messages et attente des spécialistes, `frontend_write`, `frontend_edit`, `motion_write`, `motion_edit` et `qa_run` viewport.
- **Accord requis** : `director_write`, `director_edit`, `director_bash`, `frontend_bash`, `motion_bash`, `qa_run` avec `full_page=true`, écritures GitHub et toute action inconnue.
- **Refusés** : outils génériques `file_system.read_file`, `write_file`, `edit` et `bash` pour tous les agents. Le coordinateur utilise ses outils `director_*` à la place.

Aucun push, pull request, merge, déploiement ou publication n’est auto-approuvé. Le choix parmi les trois directions artistiques reste également humain.

`frontend_bash` et `motion_bash` acceptent seulement une liste courte de commandes de lecture, test et build. **Une commande shell n’est pas confinée techniquement à sa zone** : elle peut avoir des effets de bord via les scripts du projet. Son approbation humaine et sa relecture sont donc obligatoires. Les outils d’écriture directs, eux, refusent techniquement tout chemin hors de leur zone.

## QA navigateur

La QA nécessite un serveur démarré par le coordinateur sur `127.0.0.1`, `::1` ou `localhost`, ainsi que Playwright et Chromium **déjà installés et autorisés**. Le pilote ne les installe pas. Les tunnels et l’exposition publique sont refusés.

Le script fixe applique :

- viewports 1440×900, 768×900 et 390×844 ;
- `deviceScaleFactor = 1` et JPEG qualité 70 ;
- captures viewport privilégiées ;
- full-page limité à 4000 px, en tranches de 1200 px maximum ;
- six images analysées maximum par tour, complétées par les métriques DOM ;
- console, métadonnées, performances, débordements, chevauchements, contrastes simples, clavier et arbre d’accessibilité lorsque disponibles.

Si Playwright ou Chromium manque, `qa_run` retourne `not_executed` avec la raison. L’analyse visuelle des images n’est pas fournie par un outil expérimental : si elle est indisponible, le rapport doit le déclarer au lieu de prétendre avoir inspecté les captures.

## Contexte et limites de session

Une session réelle a échoué avec `session_continuation_too_large` : 2 709 437 octets pour une limite de 2 031 616 octets, avec sept images au moment de la compaction. La révision applique les limites suivantes :

- lectures texte par fenêtres de 12 000 caractères par défaut, 32 000 maximum, avec `offset` et `next_offset` ;
- fichiers sources limités à 1 Mo et écrits à 50 Ko par outil ;
- sorties de commandes limitées à 8 000 caractères ;
- images et fichiers binaires refusés dans la conversation, y compris par les garde-fous ; seuls leurs chemins et les métriques DOM sont transmis ;
- compaction à 60 000 tokens pour le coordinateur et 50 000 pour chaque sous-agent ;
- 120 itérations maximum pour le coordinateur et 24 à 48 selon le spécialiste ;
- briefs de 1500 mots et résultats de spécialistes de 1000 mots maximum.

Ces mesures réduisent le risque de saturation mais ne suppriment pas toutes les limites de plateforme. Après `session_failed`, `session_continuation_too_large` ou un avertissement de compaction, il faut **arrêter le tour et ouvrir une nouvelle session** plutôt que répéter les appels dans l’historique saturé.

## Vérifications locales

Depuis ce dossier :

```bash
uv sync --frozen --no-dev
AGENTS_SDK_TELEMETRY_ENABLED=0 AGENTS_SDK_STUDIO_TRACING_ENABLED=0 uv run python -m unittest discover -s tests -v
AGENTS_SDK_TELEMETRY_ENABLED=0 AGENTS_SDK_STUDIO_TRACING_ENABLED=0 uv run agents info
```

Les tests utilisent la bibliothèque standard `unittest` et des modèles scriptés. Ils ne font aucun appel de modèle externe. Ils couvrent le routage, les permissions, les zones, l’idempotence, les secrets, les URL publiques, la délégation SDK réelle avec modèle scripté, le refus d’un sous-agent générique et le fallback QA sans Playwright.

Ces tests ne prouvent pas le comportement du déploiement géré, les connecteurs dans le navigateur, une recherche web réelle ou un rendu Chromium réel. Ces points restent des critères d’acceptation du pilote après déploiement.

## Utilisation dans le navigateur après approbation

Le déploiement est une opération distincte qui nécessite votre approbation explicite. Il construit le commit poussé, pas les fichiers locaux non commités.

Depuis la racine du dépôt, après push autorisé :

```bash
uv run agents deploy etat-art-site
```

Ensuite :

1. Ouvrir le lien **Try the agent → in Vibe Code Web** exactement affiché par la commande. Il pointe vers la session gérée `etat-art-site` ; ne pas utiliser une session Vibe Code ordinaire.
2. Démarrer une nouvelle session avec cet agent géré.
3. Donner le brief, le dépôt `owner/repo`, la branche, le chemin du site et le périmètre de refonte autorisé.
4. Demander d’abord la recherche sourcée, les rapports UX/contenu et les trois directions, sans modification de fichier.
5. Choisir une direction dans la conversation. Les écritures dans les zones de travail sont ensuite automatiques ; autoriser seulement les intégrations dans le site source, les commandes shell, le `full_page` et les opérations GitHub présentées.
6. Examiner les approbations, les fichiers produits, le rapport QA et les tests non exécutés avant toute livraison.

Exemple de premier message :

```text
Lis le brief du dépôt owner/repo, branche main, site dans site/.
Effectue d’abord l’état de l’art avec des URL réellement consultées, puis délègue UX et contenu.
Présente exactement trois directions artistiques et attends mon choix.
Ne modifie aucun fichier et ne publie rien à ce stade.
```

La logique de branches dédiées, checkpoints, reprise et traitement par lots reste désactivée par défaut. Après une approbation explicite pour une opération précise, elle doit réutiliser les branches et PR existantes et rester idempotente.
