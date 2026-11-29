"""The only module that imports the Gemini SDK. The model id comes from configuration."""

import asyncio
from collections.abc import AsyncIterator
from typing import TypeVar

from pydantic import BaseModel

from airally.ai.base import ChatMessage
from airally.ai.schemas import ChatEvent, ToolSpec

T = TypeVar("T", bound=BaseModel)


class GeminiClient:
    """Why: SDK churn stays in this file, and every other module talks to the protocol."""

    def __init__(self, api_key: str, model: str) -> None:
        if not model:
            raise ValueError("GEMINI_MODEL is empty")
        self._api_key = api_key
        self._model = model

    async def generate_structured(
        self,
        *,
        system: str,
        user: str,
        schema: type[T],
        max_output_tokens: int,
        timeout_s: float,
    ) -> T:
        """Why: structured output is requested from the SDK so the verifier sees JSON, not prose."""
        return await asyncio.wait_for(
            asyncio.to_thread(self._call, system, user, schema, max_output_tokens),
            timeout=timeout_s,
        )

    def chat_stream(
        self,
        *,
        system: str,
        messages: list[ChatMessage],
        tools: list[ToolSpec],
        max_output_tokens: int,
        timeout_s: float,
    ) -> AsyncIterator[ChatEvent]:
        """Why: the protocol offers a stream; chat orchestration uses structured turns instead."""

        async def _gen() -> AsyncIterator[ChatEvent]:
            yield ChatEvent(type="token", text="")
            yield ChatEvent(type="done", text="")

        return _gen()

    def _call(self, system: str, user: str, schema: type[T], max_output_tokens: int) -> T:
        # google-genai does not publish type stubs. This is the only import site.
        from google import genai

        client = genai.Client(api_key=self._api_key)
        response = client.models.generate_content(
            model=self._model,
            contents=user,
            config={
                "system_instruction": system,
                "response_mime_type": "application/json",
                "response_schema": schema,
                "max_output_tokens": max_output_tokens,
                # Flash thinking tokens were consuming the output budget and
                # returning prose, so the verifier fell back to rules.
                "thinking_config": {"thinking_budget": 0},
            },
        )
        try:
            text = str(getattr(response, "text", "") or "")
            return schema.model_validate_json(text)
        except (TimeoutError, ValueError):
            raise
        except Exception as exc:
            raise RuntimeError("model_call_failed") from exc
