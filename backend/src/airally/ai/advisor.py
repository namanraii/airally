"""One structured call, one repair, then the rule narrative."""

from typing import Literal

from airally.ai.base import LLMClient
from airally.ai.breaker import Breaker
from airally.ai.fallback import fallback_narrative
from airally.ai.prompts_io import plan_prompt, system_prompt
from airally.ai.schemas import PlanNarrative
from airally.ai.verifier import verify
from airally.domain.models import PlanFacts

_REPAIR = "\nThe previous output failed validation. Use only slots and known action ids.\n"
_FAULTS = (TimeoutError, RuntimeError, ValueError, OSError)


class Advisor:
    """Why: the plan path has exactly one happy-path model call, and a tested way down."""

    def __init__(self, client: LLMClient, breaker: Breaker, *, timeout_s: float, max_tokens: int) -> None:
        self._client = client
        self._breaker = breaker
        self._timeout_s = timeout_s
        self._max_tokens = max_tokens
        self.calls = 0

    async def narrate(self, facts: PlanFacts, slots: dict[str, str]) -> tuple[PlanNarrative, Literal["gemini", "rules"]]:
        """Why: callers always get a narrative, and the source badge says who wrote it."""
        if not self._breaker.allow():
            return fallback_narrative(facts, slots), "rules"
        user = plan_prompt(facts)
        first = await self._attempt(facts, slots, user)
        if first is not None:
            self._breaker.ok()
            return first, "gemini"
        self._breaker.fail()
        if not self._breaker.allow():
            return fallback_narrative(facts, slots), "rules"
        second = await self._attempt(facts, slots, user + _REPAIR)
        if second is not None:
            self._breaker.ok()
            return second, "gemini"
        self._breaker.fail()
        return fallback_narrative(facts, slots), "rules"

    async def _attempt(self, facts: PlanFacts, slots: dict[str, str], user: str) -> PlanNarrative | None:
        self.calls += 1
        try:
            raw = await self._client.generate_structured(
                system=system_prompt(),
                user=user,
                schema=PlanNarrative,
                max_output_tokens=self._max_tokens,
                timeout_s=self._timeout_s,
            )
            return verify(raw, facts, slots)
        except _FAULTS:
            return None
