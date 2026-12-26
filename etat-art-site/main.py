import asyncio
from pathlib import Path
from typing import Any, Sequence

from mistralai import agents

from web_studio_tools import (
    PERMISSION_POLICY,
    SafetyGuardrail,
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
) -> agents.Subagent:
    return agents.Subagent(
        name=name,
        description=description,
        instructions=load_prompt(name),
        max_iterations=max_iterations,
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
        sandbox_access="none",
    )


def build_subagents(*, include_skills: bool = True) -> list[agents.Subagent]:
    return [
        specialist(
            name="ux-strategist",
            description="Déléguer pour l’audience, l’arborescence, les parcours, les wireframes mobiles et les critères UX ; rapport texte sans modification.",
            skill="ux-strategy",
            tools=[],
            max_iterations=40,
            include_skills=include_skills,
        ),
        specialist(
            name="art-director",
            description="Déléguer pour trois concepts visuels sourcés puis les design tokens après choix humain ; aucune écriture ni développement.",
            skill="art-direction",
            tools=[],
            max_iterations=50,
            include_skills=include_skills,
        ),
        specialist(
            name="content-seo",
            description="Déléguer pour les textes réels, la microcopy, les alternatives, les métadonnées SEO et la relecture ; aucun fichier modifié.",
            skill="content-seo",
            tools=[],
            max_iterations=40,
            include_skills=include_skills,
        ),
        specialist(
            name="frontend-engineer",
            description="Déléguer après validation pour les composants responsives et accessibles dans .web-studio/work/frontend/ uniquement.",
            skill="frontend-production",
            tools=[frontend_write, frontend_edit, frontend_bash],
            max_iterations=80,
            include_skills=include_skills,
        ),
        specialist(
            name="motion-assets",
            description="Déléguer après validation pour les assets optimisés et le motion reduced dans .web-studio/work/motion/ uniquement.",
            skill="motion-assets",
            tools=[motion_write, motion_edit, motion_bash],
            max_iterations=60,
            include_skills=include_skills,
        ),
        specialist(
            name="qa-reviewer",
            description="Déléguer pour les captures et métriques du rendu loopback avec qa_run ; aucun edit source et verdict probant ou non exécuté.",
            skill="visual-qa",
            tools=[qa_run],
            max_iterations=60,
            include_skills=include_skills,
        ),
    ]


def coordinator_connectors() -> list[Any]:
    return [agents.connector("github_app"), agents.pattern.connector.WebSearch()]


def build_agent(
    *,
    environment: Any = None,
    connectors: Sequence[Any] | None = None,
    include_skills: bool = True,
) -> agents.Agent:
    if environment is None:
        environment = agents.MistralSandbox(network=agents.Network.all(), access="full")
    if connectors is None:
        connectors = coordinator_connectors()
    return agents.Agent(
        model="mistral-5-flash",
        name="etat-art-site",
        description="Web Director : coordonne six spécialistes pour concevoir, implémenter et vérifier un site professionnel avec approbations humaines.",
        instructions=load_prompt("web-director"),
        max_iterations=300,
        tools=[],
        builtins=agents.Builtins(
            skills=include_skills,
            subagents=True,
            programmatic_tool_calling=True,
            background_processes=False,
        ),
        permission_mode="auto",
        permission_policy=PERMISSION_POLICY,
        subagents=build_subagents(include_skills=include_skills),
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
