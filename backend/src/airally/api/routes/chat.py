"""Streaming follow-up chat."""

import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from airally.api.deps import get_services
from airally.services.chat import answer_chat
from airally.services.contracts import ChatRequest
from airally.services.runtime import Services

router = APIRouter()


@router.post("/chat")
async def chat(body: ChatRequest, services: Services = Depends(get_services)) -> StreamingResponse:
    """Why: the answer is streamed, but it is computed before the first token so tools stay bounded."""
    text, source = await answer_chat(services, body)
    return StreamingResponse(_events(text, source), media_type="text/event-stream")


async def _events(text: str, source: str) -> AsyncIterator[str]:
    words = text.split(" ")
    for index, word in enumerate(words):
        piece = word if index == len(words) - 1 else word + " "
        yield f"data: {json.dumps({'type': 'token', 'text': piece})}\n\n"
    yield f"data: {json.dumps({'type': 'done', 'narrative_source': source})}\n\n"
