import unittest

from mistralai import agents

from context_budget import (
    MAX_IMAGE_URI_CHARS,
    MAX_TEXT_CHARS_PER_TURN,
    ToolResultBudgetHook,
)


@agents.tool(description="Return a small test image")
def small_test_image() -> agents.ToolResult:
    uri = "data:image/jpeg;base64," + "a" * 1_000
    return agents.ToolResult(
        content=[agents.ImageContentBlock(uri=uri, mediaType="image/jpeg")]
    )


def text_content(result: agents.ToolResult) -> str:
    return "\n".join(
        block.text for block in result.content if getattr(block, "type", None) == "text"
    )


def image_content(result: agents.ToolResult) -> list:
    return [block for block in result.content if getattr(block, "type", None) == "image"]


class ToolResultBudgetHookTest(unittest.IsolatedAsyncioTestCase):
    async def run_hook(
        self,
        hook: ToolResultBudgetHook,
        tool_result: agents.ToolResult,
        turn_id: str = "turn-1",
        call_id: str = "call-1",
    ) -> agents.ToolResult:
        call = agents.hook.PostToolCall(
            turn_id=turn_id,
            tool_name="test",
            tool_id="client.test",
            tool_call_id=call_id,
            arguments={},
            tool_result=tool_result,
        )
        continued = await hook.post_tool_call(None, call)
        return continued.tool_result

    async def test_small_result_is_preserved(self) -> None:
        hook = ToolResultBudgetHook()
        result = await self.run_hook(
            hook,
            agents.ToolResult(
                content=[agents.TextContentBlock(text="ok")],
                structured_content={"ok": True},
            ),
        )
        self.assertEqual(text_content(result), "ok")
        self.assertEqual(result.structured_content, {"ok": True})

    async def test_large_text_and_structured_content_are_truncated(self) -> None:
        hook = ToolResultBudgetHook()
        result = await self.run_hook(
            hook,
            agents.ToolResult(
                content=[agents.TextContentBlock(text="x" * 20_000)],
                structured_content={"stdout": "y" * 20_000},
            ),
        )
        self.assertIn("Tronqué", text_content(result))
        self.assertLessEqual(len(text_content(result)), 24_100)
        self.assertTrue(result.structured_content["truncated"])
        self.assertLessEqual(hook.text_chars, MAX_TEXT_CHARS_PER_TURN)

    async def test_oversized_image_is_replaced_with_compression_instruction(self) -> None:
        hook = ToolResultBudgetHook()
        uri = "data:image/jpeg;base64," + "a" * MAX_IMAGE_URI_CHARS
        result = await self.run_hook(
            hook,
            agents.ToolResult(
                content=[agents.ImageContentBlock(uri=uri, mediaType="image/jpeg")]
            ),
        )
        self.assertEqual(image_content(result), [])
        self.assertIn("Compresse-la", text_content(result))
        self.assertEqual(hook.image_count, 0)

    async def test_image_limit_resets_on_a_new_turn(self) -> None:
        hook = ToolResultBudgetHook()
        uri = "data:image/jpeg;base64," + "a" * 1_000
        for index in range(5):
            result = await self.run_hook(
                hook,
                agents.ToolResult(
                    content=[agents.ImageContentBlock(uri=uri, mediaType="image/jpeg")]
                ),
                call_id=f"call-{index}",
            )
            if index < 4:
                self.assertEqual(len(image_content(result)), 1)
            else:
                self.assertEqual(image_content(result), [])
                self.assertIn("Budget d'images", text_content(result))
        self.assertEqual(hook.image_count, 4)

        result = await self.run_hook(
            hook,
            agents.ToolResult(
                content=[agents.ImageContentBlock(uri=uri, mediaType="image/jpeg")]
            ),
            turn_id="turn-2",
        )
        self.assertEqual(len(image_content(result)), 1)
        self.assertEqual(hook.image_count, 1)
        self.assertEqual(hook.turn_id, "turn-2")

    async def test_text_budget_notice_is_emitted_once(self) -> None:
        hook = ToolResultBudgetHook(turn_id="turn-1", text_chars=MAX_TEXT_CHARS_PER_TURN - 10)
        await self.run_hook(
            hook,
            agents.ToolResult(content=[agents.TextContentBlock(text="x" * 1_000)]),
            call_id="call-1",
        )
        result = await self.run_hook(
            hook,
            agents.ToolResult(content=[agents.TextContentBlock(text="y" * 1_000)]),
            call_id="call-2",
        )
        self.assertIn("Budget de contexte", text_content(result))
        self.assertTrue(hook.text_budget_notified)

        result = await self.run_hook(
            hook,
            agents.ToolResult(content=[agents.TextContentBlock(text="z" * 1_000)]),
            call_id="call-3",
        )
        self.assertEqual(text_content(result), "")

    async def test_sdk_session_preserves_image_budget_between_calls(self) -> None:
        steps = [
            agents.testing.run_typescript("return await tools.client.small_test_image({})")
            for _ in range(5)
        ]
        steps.append(agents.testing.reply("done"))
        scripted = agents.testing.ScriptedModel(steps)
        test_agent = agents.Agent(
            model="mistral-large-latest",
            name="context-budget-test",
            instructions="Test the context budget hook.",
            tools=[small_test_image],
            hooks=[ToolResultBudgetHook()],
            max_iterations=20,
        ).override(model=scripted)

        async with agents.local_runtime():
            session = await test_agent.start_session()
            try:
                state = await session.run("Call the tool five times.")
                self.assertIsInstance(state, agents.Completed)
                entries = [
                    event.entry
                    async for event in session.turn(state.turn_id).iter_events()
                    if isinstance(event, agents.EntryCompleted)
                ]
            finally:
                await session.cancel()

        scripted.assert_consumed()
        results = [
            entry
            for entry in entries
            if isinstance(entry, agents.ToolResultEntry)
            and (entry.name or "").endswith("small_test_image")
        ]
        self.assertEqual(len(results), 5)
        image_counts = [
            sum(1 for block in result.content if getattr(block, "type", None) == "image")
            for result in results
        ]
        self.assertEqual(image_counts, [1, 1, 1, 1, 0])
        self.assertIn("Budget d'images", text_content(results[-1]))


if __name__ == "__main__":
    unittest.main()
