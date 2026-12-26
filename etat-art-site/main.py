import asyncio
from pathlib import Path
from typing import Any, Sequence

from mistralai import agents

from web_studio_tools import (
    SafetyGuardrail,
    build_permission_policy,
    director_bash,
    director_edit,
    director_read,
    director_write,
    frontend_bash,
    frontend_edit,
    frontend_write,
    motion_bash,
    motion_edit,
    motion_write,
    qa_run,
    read_project_file,
)

PROJECT_DIR = Path(__file__).resolve().parent
ROOT_MAX_ITERATIONS = 120
ROOT_AUTO_COMPACT_THRESHOLD = 60_000
CHILD_AUTO_COMPACT_THRESHOLD = 50_000
SHARED_CONTEXT_INSTRUCTIONS = """

## Limite de contexte et outils effectifs
- Réponds en moins de 1000 mots avec des chemins et des extraits courts, jamais un fichier complet ou une image.
- Les outils génériques `file_system` sont refusés par la politique, même s’ils sont visibles : utilise uniquement tes outils métier.
- Si le sandbox ou un outil est indisponible, déclare le contrôle non exécuté avec la raison au lieu de simuler.
"""
ROOT_CONTEXT_INSTRUCTIONS = """

## Autonomie contrôlée et préservation du contexte
- Utilise `director_read` pour les lectures bornées, `director_write` et `director_edit` pour intégrer le site après approbation, et `director_bash` pour toute commande après approbation. Les outils génériques `file_system` sont refusés.
- Sont automatiques : lectures bornées, recherche web, lectures GitHub autorisées, skills, délégation et écritures dans les trois zones de travail. `qa_run` avec `full_page=true`, les commandes shell, les intégrations dans le site source et les écritures GitHub demandent toujours un accord.
- N’injecte jamais une image ou un binaire dans la conversation et ne contourne pas cette règle par le shell. Transmets des chemins, des extraits et des métriques DOM.
- Limite chaque brief à 1500 mots et chaque résultat de spécialiste à 1000 mots. Ne copie pas de fichiers complets dans les messages.
- Si un avertissement de compaction ou une limite de plateforme apparaît, arrête le tour et demande une nouvelle session au lieu de répéter les appels ou de poursuivre l’historique saturé.
"""


def load_prompt(name: str) -> str:
    return (PROJECT_DIR / "prompts" / f"{name}.md").read_text(encoding="utf-8")


def load_skill(name: str) -> agents.LocalSkillBundle:
    return agents.LocalSkillBundle.from_directory(PROJECT_DIR / "skills" / name)


def specialist(
    *,
    name: str,
    description: str,
    skill: str,
    tools: Sequence[Any],
    max_iterations: int,
    include_skills: bool,
    sandbox_access: str,
) -> agents.Subagent:
    return agents.Subagent(
        name=name,
        description=description,
        instructions=load_prompt(name) + SHARED_CONTEXT_INSTRUCTIONS,
        max_iterations=max_iterations,
        auto_compact_threshold=CHILD_AUTO_COMPACT_THRESHOLD,
        tools=[read_project_file, *tools],
        hooks=[],
        mcps={},
        connectors=[],
        skills=[load_skill(skill)] if include_skills else [],
        subagents=[],
        builtins=agents.Builtins(
            skills=include_skills,
            subagents=False,
            programmatic_tool_calling=False,
            background_processes=False,
        ),
        sandbox_access=sandbox_access,
    )


def build_subagents(
    *,
    include_skills: bool = True,
    sandbox_access: str = "files",
) -> list[agents.Subagent]:
    return [
        specialist(
            name="ux-strategist",
            description="Déléguer pour l’audience, l’arborescence, les parcours, les wireframes mobiles et les critères UX ; rapport texte sans modification.",
            skill="ux-strategy",
            tools=[],
            max_iterations=24,
            include_skills=include_skills,
            sandbox_access=sandbox_access,
        ),
        specialist(
            name="art-director",
            description="Déléguer pour trois concepts visuels sourcés puis les design tokens après choix humain ; aucune écriture ni développement.",
            skill="art-direction",
            tools=[],
            max_iterations=32,
            include_skills=include_skills,
            sandbox_access=sandbox_access,
        ),
        specialist(
            name="content-seo",
            description="Déléguer pour les textes réels, la microcopy, les alternatives, les métadonnées SEO et la relecture ; aucun fichier modifié.",
            skill="content-seo",
            tools=[],
            max_iterations=24,
            include_skills=include_skills,
            sandbox_access=sandbox_access,
        ),
        specialist(
            name="frontend-engineer",
            description="Déléguer après validation pour les composants responsives et accessibles dans .web-studio/work/frontend/ uniquement.",
            skill="frontend-production",
            tools=[frontend_write, frontend_edit, frontend_bash],
            max_iterations=48,
            include_skills=include_skills,
            sandbox_access=sandbox_access,
        ),
        specialist(
            name="motion-assets",
            description="Déléguer après validation pour les assets optimisés et le motion reduced dans .web-studio/work/motion/ uniquement.",
            skill="motion-assets",
            tools=[motion_write, motion_edit, motion_bash],
            max_iterations=36,
            include_skills=include_skills,
            sandbox_access=sandbox_access,
        ),
        specialist(
            name="qa-reviewer",
            description="Déléguer pour les captures et métriques du rendu loopback avec qa_run ; aucun edit source et verdict probant ou non exécuté.",
            skill="visual-qa",
            tools=[qa_run],
            max_iterations=36,
            include_skills=include_skills,
            sandbox_access=sandbox_access,
        ),
    ]


def coordinator_connectors() -> list[Any]:
    return [agents.connector("github_app"), agents.pattern.connector.WebSearch()]


def coordinator_tools() -> list[Any]:
    return [director_read, director_write, director_edit, director_bash]


def build_agent(
    *,
    environment: Any = None,
    connectors: Sequence[Any] | None = None,
    include_skills: bool = True,
    subagent_sandbox_access: str = "files",
    auto_scoped_writes: bool = True,
) -> agents.Agent:
    if environment is None:
        environment = agents.MistralSandbox(network=agents.Network.all(), access="full")
    if connectors is None:
        connectors = coordinator_connectors()
    return agents.Agent(
        model="mistral-5-flash",
        name="etat-art-site",
        description="Web Director autonome pour les lectures et zones de travail, avec approbations pour shell, intégration et publication.",
        instructions=load_prompt("web-director") + ROOT_CONTEXT_INSTRUCTIONS,
        max_iterations=ROOT_MAX_ITERATIONS,
        auto_compact_threshold=ROOT_AUTO_COMPACT_THRESHOLD,
        tools=coordinator_tools(),
        builtins=agents.Builtins(
            skills=include_skills,
            subagents=True,
            programmatic_tool_calling=True,
            background_processes=False,
        ),
        permission_mode="auto",
        permission_policy=build_permission_policy(
            include_skills=include_skills,
            auto_scoped_writes=auto_scoped_writes,
        ),
        subagents=build_subagents(
            include_skills=include_skills,
            sandbox_access=subagent_sandbox_access,
        ),
        subagent_policy=agents.SubagentPolicy(
            concurrent_child_turn_limit=6,
            max_depth=1,
            idle_message_starts="direct_children",
        ),
        environment=environment,
        connectors=list(connectors),
        mcps={},
        skills=[load_skill("web-orchestration")] if include_skills else [],
        hooks=[],
        guardrails=[SafetyGuardrail()],
    )


agent = build_agent()


async def main() -> None:
    session = await agent.start_session()
    print(f"Session {session.session_id} — Web Director prêt, six spécialistes déclarés.")
    print("Fournis le brief, le dépôt GitHub (owner/repo), la branche et le chemin du site.")
    while True:
        try:
            message = input("> ")
        except (EOFError, KeyboardInterrupt):
            break
        if not message.strip():
            continue
        state = await session.run(message)
        print(state.text)
    await session.cancel()


if __name__ == "__main__":
    asyncio.run(main())
