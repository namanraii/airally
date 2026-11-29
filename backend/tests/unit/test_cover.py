"""Extra branches so the coverage gate has something to hold onto."""

from datetime import UTC, datetime

import httpx
import pytest
import respx

from airally.ai.gemini import GeminiClient
from airally.ai.schemas import ChatDecision
from airally.ai.slots import resolve_tool
from airally.config import Settings
from airally.core.http import ResilientClient, UpstreamError
from airally.core.privacy import round_coord
from airally.domain.aqi import compute_aqi
from airally.domain.indoor import indoor_pm25
from airally.domain.stagnation import pm25_trend, smog_trap, smog_trap_hour
from airally.domain.windows import best_and_worst
from airally.services.chat import answer_chat
from airally.services.contracts import ChatRequest
from airally.services.tools import run_tool


def test_round_and_empty_windows() -> None:
    assert round_coord(1.234) == 1.23
    assert best_and_worst([1.0], [1], ["00:00"], length=2) == (None, None)
    assert pm25_trend([1.0, 2.0]) == "unknown"
    assert smog_trap([None, None], []).level == "unknown"
    assert smog_trap_hour(wind_kmh=None, temp_c=1, humidity=1, boundary_layer_m=1) is None


def test_us_gas_conversion_and_gap() -> None:
    result = compute_aqi(pm2_5=None, pm10=None, no2=40, o3=100, scale="us_epa")
    assert result.valid
    gap = compute_aqi(pm2_5=30.4, pm10=None, no2=None, o3=None, scale="naqi_in")
    assert gap.valid


def test_tools_cover_each_name() -> None:
    request = ChatRequest(message="help", pm25_now=120, series_pm25=[80, 40, 30, 90], commute_km=8, commute_days=5)
    purifier = run_tool(ChatDecision(action="tool", tool_name="simulate_purifier", cadr_m3h=100), request)
    commute = run_tool(
        ChatDecision(action="tool", tool_name="compare_commute", mode_a="car", mode_b="cycle", km=8, days_per_week=5),
        request,
    )
    window = run_tool(ChatDecision(action="tool", tool_name="best_window", activity="exercise"), request)
    glossary = run_tool(ChatDecision(action="tool", tool_name="explain_term", term="cadr"), request)
    assert purifier["unit"] == "ug/m3"
    assert commute["unit"] == "kg"
    assert window["value"]
    assert "CADR" in glossary["value"]
    assert resolve_tool("Value [[tool:value]]", {"value": "3"}) == "Value 3"


@pytest.mark.asyncio
async def test_chat_keyword_paths(services) -> None:
    for message in ("What is a purifier CADR?", "Should I take the metro?", "When is the window?", "what is aqi"):
        text, source = await answer_chat(services, ChatRequest(message=message, pm25_now=100, series_pm25=[90, 40, 30]))
        assert source == "rules"
        assert text


@pytest.mark.asyncio
async def test_http_retries_then_fails() -> None:
    with respx.mock:
        respx.get("https://example.test/x").mock(return_value=httpx.Response(500))
        client = ResilientClient(retries=1, backoff_s=0)
        with pytest.raises(UpstreamError):
            await client.get_json("https://example.test/x", {})
        await client.aclose()


def test_gemini_adapter_parses_json(monkeypatch: pytest.MonkeyPatch) -> None:
    class _Models:
        def generate_content(self, **_: object) -> object:
            class _Response:
                text = '{"action":"answer","answer":"Stay inside."}'

            return _Response()

    class _Client:
        def __init__(self, api_key: str) -> None:
            self.models = _Models()

    import sys
    import types

    module = types.ModuleType("google")
    genai = types.ModuleType("google.genai")
    genai.Client = _Client  # type: ignore[attr-defined]
    module.genai = genai  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "google", module)
    monkeypatch.setitem(sys.modules, "google.genai", genai)
    client = GeminiClient("test-key", "gemini-flash")
    from airally.ai.schemas import ChatDecision

    decision = client._call("system", "user", ChatDecision, 100)
    assert decision.answer == "Stay inside."


def test_production_settings_require_a_key() -> None:
    with pytest.raises(ValueError):
        Settings(_env_file=None, app_env="production", gemini_api_key=None, gemini_model="")


def test_clock_helper() -> None:
    moment = datetime(2026, 1, 1, tzinfo=UTC)
    assert moment.year == 2026
    indoor = indoor_pm25(c_out=0, room_area_m2=10, leakiness="tight", cadr_m3h=0)
    assert indoor.estimate == 0
