"""Provider protocol. Only gemini.py imports the vendor SDK."""

from collections.abc import AsyncIterator
from typing import Protocol, TypeVar

from pydantic import BaseModel

from airally.ai.schemas import ChatEvent, ToolSpec

T = TypeVar("T", bound=BaseModel)


class ChatMessage(BaseModel):
    """Why: chat history is a role plus text, capped by the route that builds it."""

    role: str
    content: str


class LLMClient(Protocol):
    """Why: the app needs two operations from a model, and tests can fake both."""

    async def generate_structured(
        self,
        *,
        system: str,
        user: str,
        schema: type[T],
        max_output_tokens: int,
        timeout_s: float,
    ) -> T:
        """Why: the model returns a schema, and the caller fills every number afterwards."""
        ...

    def chat_stream(
        self,
        *,
        system: str,
        messages: list[ChatMessage],
        tools: list[ToolSpec],
        max_output_tokens: int,
        timeout_s: float,
    ) -> AsyncIterator[ChatEvent]:
        """Why: chat can stream tokens, while the tools stay on the server."""
        ...
