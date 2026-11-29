"""Deterministic chat tools. The model may choose one. The tool computes the number."""

from airally.ai.schemas import ChatDecision
from airally.domain.impact_travel import mode_factor
from airally.domain.indoor import indoor_pm25
from airally.domain.windows import best_and_worst
from airally.knowledge.loader import factor, load_knowledge
from airally.services.contracts import ChatRequest

_GLOSSARY = {
    "aqi": {
        "en": "AQI folds several pollutants into one category so you can compare hours and cities.",
        "hi": "AQI कई प्रदूषकों को एक श्रेणी में समेटता है ताकि घंटे और शहर तुलना हो सकें।",
    },
    "pm25": {
        "en": "PM2.5 is fine particle mass. It is the pollutant that most often dominates winter smog.",
        "hi": "PM2.5 महीन कण हैं। सर्दियों की धुंध में अक्सर यही प्रमुख प्रदूषक होता है।",
    },
    "inversion": {
        "en": "A temperature inversion is a lid of warmer air that traps smoke near the ground.",
        "hi": "तापमान उलटाव गर्म हवा की परत है जो धुएँ को ज़मीन के पास रोकती है।",
    },
    "cadr": {
        "en": "CADR is how much clean air a purifier delivers each hour. Match it to the room.",
        "hi": "CADR बताता है कि प्यूरीफायर हर घंटे कितनी साफ हवा देता है। इसे कमरे से मिलाएँ।",
    },
    "n95": {
        "en": "An N95 or FFP2 is a filtering facepiece. Fit matters more than the printed filter percent.",
        "hi": "N95 या FFP2 एक फ़िल्टर वाला मास्क है। छपी प्रतिशत से ज़्यादा फिट मायने रखती है।",
    },
}


def run_tool(decision: ChatDecision, request: ChatRequest) -> dict[str, str]:
    """Why: every number in a tool answer is produced here, then dropped into a slot."""
    name = decision.tool_name or ""
    if name == "simulate_purifier":
        return _purifier(decision, request)
    if name == "compare_commute":
        return _commute(decision, request)
    if name == "best_window":
        return _window(decision, request)
    return _glossary(decision.term or "aqi", request.language)


def _purifier(decision: ChatDecision, request: ChatRequest) -> dict[str, str]:
    result = indoor_pm25(
        c_out=request.pm25_now or 0,
        room_area_m2=decision.room_area_m2 or request.room_area_m2,
        leakiness=decision.leakiness or request.leakiness,
        cadr_m3h=decision.cadr_m3h or 0,
    )
    return {"value": _n(result.estimate), "low": _n(result.low), "high": _n(result.high), "unit": "ug/m3"}


def _commute(decision: ChatDecision, request: ChatRequest) -> dict[str, str]:
    emissions = load_knowledge().emissions
    weeks = factor(emissions["weeks_per_month"]).value
    distance = (decision.km if decision.km is not None else request.commute_km) * 2
    distance *= decision.days_per_week if decision.days_per_week is not None else request.commute_days
    distance *= weeks
    current = mode_factor(decision.mode_a or request.commute_mode, emissions)
    target = mode_factor(decision.mode_b or "bus_metro", emissions)
    saved = (current - target) * distance
    low_factor = factor(emissions["proxy_range_low_factor"]).value
    high_factor = factor(emissions["proxy_range_high_factor"]).value
    return {"value": _n(saved), "low": _n(saved * low_factor), "high": _n(saved * high_factor), "unit": "kg"}


def _window(decision: ChatDecision, request: ChatRequest) -> dict[str, str]:
    values = list(request.series_pm25) or [request.pm25_now or 0]
    labels = [f"{index:02d}:00" for index in range(len(values))]
    hours = list(range(len(values)))
    length = 2 if decision.activity == "exercise" else 1
    best, _ = best_and_worst(values, hours[: len(values)], labels, length=min(length, len(values)))
    if best is None:
        return {"value": _n(values[0]), "low": _n(values[0]), "high": _n(values[0]), "unit": "ug/m3"}
    return {"value": _n(best.mean_pm25), "low": best.start, "high": best.end, "unit": "ug/m3"}


def _glossary(term: str, language: str) -> dict[str, str]:
    row = _GLOSSARY.get(term, _GLOSSARY["aqi"])
    text = row["hi"] if language == "hi" else row["en"]
    return {"value": text, "low": text, "high": text, "unit": "text"}


def _n(value: float) -> str:
    return str(int(round(value)))
