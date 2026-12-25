import asyncio

from mistralai import agents

from main import INSTRUCTIONS, agent


def test_motion_instructions() -> None:
    required_fragments = (
        "## Phase 1 — recherche et proposition, strictement en lecture seule",
        "## Phase 2 — implémentation après validation explicite",
        "**Interdit avant validation explicite**",
        "document.getAnimations()",
        "séquence ordonnée d'images",
        "plan de mouvement sous forme de tableau",
        "durée, courbe, délai",
        "interruptibles et réversibles",
        "prefers-reduced-motion: reduce",
        "navigation clavier",
        "Règles anti « look IA »",
        "interligne ≥ 1.5",
        "au plus 4 images",
        "Après 40 appels d'outils",
        "session_continuation_too_large",
    )
    normalized_instructions = " ".join(INSTRUCTIONS.split())
    for fragment in required_fragments:
        assert fragment in normalized_instructions, f"Consigne manquante : {fragment}"

    assert agent.name == "etat-art-site"
    assert agent.instructions == INSTRUCTIONS
    assert agent.max_iterations == 60
    assert agent.auto_compact_threshold == 100_000
    print("motion instruction guardrails passed")


async def test_scripted() -> None:
    scripted = agents.testing.ScriptedModel(
        [agents.testing.reply("Test OK : boucle agent fonctionnelle.")]
    )
    test_agent = agents.Agent(
        model="mistral-large-latest",
        name=agent.name,
        instructions=agent.instructions,
    )
    test_agent = test_agent.override(model=scripted)
    state = await test_agent.run("Test interne, réponds simplement.")
    assert isinstance(state, agents.Completed), state
    assert "OK" in state.text
    scripted.assert_consumed()
    print("scripted test passed:", state.text)


if __name__ == "__main__":
    test_motion_instructions()
    asyncio.run(test_scripted())
