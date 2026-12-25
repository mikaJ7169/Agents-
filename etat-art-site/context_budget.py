import json

from mistralai import agents

MAX_IMAGE_URI_CHARS = 120_000
MAX_IMAGES_PER_TURN = 4
MAX_IMAGE_URI_CHARS_PER_TURN = 400_000
MAX_TEXT_CHARS = 12_000
MAX_STRUCTURED_CHARS = 12_000
MAX_TEXT_CHARS_PER_TURN = 240_000


def _serialize(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=str)


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    suffix = f"\n[Tronqué : {len(text)} caractères au total]"
    return text[: max(0, limit - len(suffix))] + suffix


class ToolResultBudgetHook(agents.Hook):
    turn_id: str = ""
    image_count: int = 0
    image_uri_chars: int = 0
    text_chars: int = 0
    text_budget_notified: bool = False

    async def post_tool_call(
        self,
        ctx: agents.HookCallbackContext,
        result: agents.hook.PostToolCall,
    ) -> agents.hook.PostToolCallHookContinue:
        if result.turn_id != self.turn_id:
            self.turn_id = result.turn_id
            self.image_count = 0
            self.image_uri_chars = 0
            self.text_chars = 0
            self.text_budget_notified = False

        source = result.tool_result
        content = []
        structured = source.structured_content

        def add_text(text: str, limit: int = MAX_TEXT_CHARS) -> None:
            remaining = MAX_TEXT_CHARS_PER_TURN - self.text_chars
            if remaining <= 0:
                if not self.text_budget_notified:
                    notice = "Budget de contexte du tour atteint : termine avec un point d'étape."
                    content.append(agents.TextContentBlock(text=notice))
                    self.text_chars += len(notice)
                    self.text_budget_notified = True
                return
            truncated = _truncate(text, min(limit, remaining))
            if truncated:
                content.append(agents.TextContentBlock(text=truncated))
                self.text_chars += len(truncated)

        for block in source.content:
            block_type = getattr(block, "type", None)
            if block_type == "image":
                uri_chars = len(str(block.uri))
                if uri_chars > MAX_IMAGE_URI_CHARS:
                    add_text(
                        f"Image refusée ({uri_chars} caractères encodés). Compresse-la sous 80 Kio puis relis-la.",
                        1_000,
                    )
                elif (
                    self.image_count >= MAX_IMAGES_PER_TURN
                    or self.image_uri_chars + uri_chars > MAX_IMAGE_URI_CHARS_PER_TURN
                ):
                    add_text(
                        "Budget d'images du tour atteint. Utilise une planche contact compressée ou les métriques DOM, puis termine ce tour.",
                        1_000,
                    )
                else:
                    content.append(block)
                    self.image_count += 1
                    self.image_uri_chars += uri_chars
            elif block_type == "text":
                add_text(block.text)
            else:
                add_text(
                    f"Bloc {block_type or type(block).__name__} omis pour respecter le budget de contexte.",
                    1_000,
                )

        if structured is not None:
            serialized = _serialize(structured)
            if (
                len(serialized) <= MAX_STRUCTURED_CHARS
                and self.text_chars + len(serialized) <= MAX_TEXT_CHARS_PER_TURN
            ):
                self.text_chars += len(serialized)
            else:
                add_text(
                    f"Résultat structuré tronqué ({len(serialized)} caractères) :\n{serialized}",
                    MAX_STRUCTURED_CHARS,
                )
                structured = {"truncated": True, "original_chars": len(serialized)}

        return agents.hook.PostToolCallHookContinue(
            tool_result=agents.ToolResult(
                content=content,
                structured_content=structured,
                is_error=source.is_error,
                meta=source.meta,
            )
        )
