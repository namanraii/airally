"""Scoped chat. Guardrails run first. Tools compute numbers. The model only phrases them."""

from airally.ai.guardrails import screen
from airally.ai.prompts_io import chat_prompt, system_prompt
from airally.ai.schemas import ChatDecision
from airally.ai.slots import SlotError, resolve_tool
from airally.services.contracts import ChatRequest
from airally.services.runtime import Services
from airally.services.tools import run_tool

_MAX_TOOLS = 3


async def answer_chat(services: Services, request: ChatRequest) -> tuple[str, str]:
    """Why: a chat turn is either a screened refusal, a tool answer, or the rule sentence."""
    guard = screen(request.message, language=request.language)
    if guard.kind != "ok":
        return guard.message, "rules"
    text, source = await _with_model(services, request, guard.message)
    return text, source


async def _with_model(services: Services, request: ChatRequest, message: str) -> tuple[str, str]:
    prompt = chat_prompt("{}", message)
    tool_values: dict[str, str] | None = None
    for _ in range(_MAX_TOOLS):
        if not services.advisor._breaker.allow():
            break
        decision = await _decide(services, prompt)
        if decision is None:
            break
        if decision.action == "answer":
            phrased = _phrase(decision.answer, tool_values)
            if phrased is not None:
                return phrased, "gemini"
            break
        tool_values = run_tool(decision, request)
        prompt += "\nTOOL_RESULT present\n"
    return _rules(request, tool_values), "rules"


async def _decide(services: Services, prompt: str) -> ChatDecision | None:
    services.advisor.calls += 1
    try:
        raw = await services.advisor._client.generate_structured(
            system=system_prompt(),
            user=prompt,
            schema=ChatDecision,
            max_output_tokens=services.settings.llm_max_output_tokens,
            timeout_s=services.settings.llm_timeout_s,
        )
    except (TimeoutError, RuntimeError, ValueError, OSError):
        services.advisor._breaker.fail()
        return None
    if isinstance(raw, ChatDecision):
        return raw
    return None


def _phrase(text: str, tool_values: dict[str, str] | None) -> str | None:
    try:
        return resolve_tool(text, tool_values or {})
    except SlotError:
        return None


def _rules(request: ChatRequest, tool_values: dict[str, str] | None) -> str:
    if tool_values and tool_values.get("unit") == "text":
        return tool_values["value"]
    if tool_values:
        return _tool_sentence(request.language, tool_values)
    forced = _keyword(request)
    if forced is not None:
        return _tool_sentence(request.language, run_tool(forced, request))
    if request.language == "hi":
        return "मैं हवा, सुरक्षा और साफ दिनचर्या पर ही मदद कर सकता हूँ।"
    return "I can help with air quality, protection, and cleaner routines."


def _keyword(request: ChatRequest) -> ChatDecision | None:
    text = request.message.lower()
    if "purifier" in text or "cadr" in text or "प्यूरी" in text:
        return ChatDecision(action="tool", tool_name="simulate_purifier", cadr_m3h=200, room_area_m2=request.room_area_m2)
    if "metro" in text or "commute" in text or "बस" in text:
        return ChatDecision(action="tool", tool_name="compare_commute", mode_b="bus_metro", km=request.commute_km or 5, days_per_week=request.commute_days or 5)
    if "window" in text or "when" in text or "कब" in text:
        return ChatDecision(action="tool", tool_name="best_window", activity="exercise")
    if "what is" in text or "क्या है" in text:
        return ChatDecision(action="tool", tool_name="explain_term", term="aqi")
    return None


def _tool_sentence(language: str, values: dict[str, str]) -> str:
    if language == "hi":
        return f"अनुमान {values['value']} है, सीमा {values['low']} से {values['high']} {values['unit']}।"
    return f"The estimate is {values['value']} {values['unit']}, with a range from {values['low']} to {values['high']}."
