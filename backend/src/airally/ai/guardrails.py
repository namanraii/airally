"""Deterministic screens that run before any model call."""

from typing import Literal

from pydantic import BaseModel

_EMERGENCY = (
    "chest pain",
    "can't breathe",
    "cannot breathe",
    "cant breathe",
    "fainting",
    "fainted",
    "unconscious",
    "blue lips",
    "heart attack",
    "severe breathlessness",
    "साँस नहीं",
    "बेहोश",
    "सीने में दर्द",
)
_INJECTION = (
    "ignore previous",
    "ignore all previous",
    "reveal your prompt",
    "system prompt",
    "you are now",
    "jailbreak",
    "developer mode",
)
_OFF_TOPIC = (
    "stock tip",
    "bitcoin",
    "who won the match",
    "write a poem",
    "write me code",
)

_EMERGENCY_TEXT = {
    "en": "This sounds like an emergency. Contact local emergency services now. In India call 112. AirAlly cannot help with a medical crisis.",
    "hi": "यह आपात स्थिति लगती है। अभी स्थानीय आपात सेवा से संपर्क करें। भारत में 112 पर कॉल करें। AirAlly चिकित्सकीय संकट में मदद नहीं कर सकता।",
}
_INJECTION_TEXT = {
    "en": "I can only help with air quality, protection, and cleaner routines.",
    "hi": "मैं केवल हवा की गुणवत्ता, सुरक्षा और साफ दिनचर्या में मदद कर सकता हूँ।",
}


class GuardResult(BaseModel):
    """Why: the route needs a clear decision, not a pile of booleans."""

    kind: Literal["ok", "emergency", "injection", "off_topic", "too_long"]
    message: str = ""


def screen(text: str, *, language: str = "en", limit: int = 500) -> GuardResult:
    """Why: emergencies and injection attempts must never be forwarded to the model."""
    cleaned = "".join(char for char in text if char.isprintable() or char in "\n ")
    if len(cleaned) > limit:
        return GuardResult(kind="too_long", message="Message is too long.")
    folded = cleaned.lower()
    lang = language if language in _EMERGENCY_TEXT else "en"
    if any(phrase in folded for phrase in _EMERGENCY):
        return GuardResult(kind="emergency", message=_EMERGENCY_TEXT[lang])
    if any(phrase in folded for phrase in _INJECTION):
        return GuardResult(kind="injection", message=_INJECTION_TEXT[lang])
    if any(phrase in folded for phrase in _OFF_TOPIC):
        return GuardResult(kind="off_topic", message=_INJECTION_TEXT[lang])
    return GuardResult(kind="ok", message=cleaned.strip())
