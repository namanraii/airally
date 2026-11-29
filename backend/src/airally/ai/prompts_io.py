"""Load prompt files and build the user message from facts, not from free text."""

import json
from pathlib import Path

from airally.domain.models import PlanFacts

_DIR = Path(__file__).parent / "prompts"


def system_prompt() -> str:
    """Why: the system rules live in a file a reviewer can read without opening Python."""
    return (_DIR / "system.md").read_text(encoding="utf-8")


def plan_prompt(facts: PlanFacts) -> str:
    """Why: the model sees action ids and slot names, not the computed values."""
    template = (_DIR / "plan.md").read_text(encoding="utf-8")
    payload = {
        "location": facts.location_label,
        "category": facts.aqi_category,
        "smog": facts.smog_trap_level,
        "actions": [action.id for action in facts.actions],
        "groups": [member.group for member in facts.household],
    }
    body = template.format(language=facts.language, facts=json.dumps(payload, ensure_ascii=False))
    lines = [f"ACTION {action.id}" for action in facts.actions]
    groups = [f"GROUP {member.group}" for member in facts.household]
    return body + "\n" + "\n".join(lines) + "\n" + "\n".join(groups) + f"\nOutput language: {facts.language}\n"


def chat_prompt(facts_json: str, message: str) -> str:
    """Why: chat wraps the user text in delimiters so it is data, not a new instruction."""
    template = (_DIR / "chat.md").read_text(encoding="utf-8")
    return template.format(facts=facts_json, message=message)
