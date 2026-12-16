import asyncio

from mistralai import agents

from main import agent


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
    print("scripted test passed:", state.text)


if __name__ == "__main__":
    asyncio.run(test_scripted())
