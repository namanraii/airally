"""Route behaviour, headers, limits, and the stale-cache path."""

import pytest
from fastapi.testclient import TestClient
from tests.conftest import sample_request

from airally.config import Settings
from airally.main import create_app
from airally.services.runtime import Services


def test_security_headers_present_on_all_routes(client: TestClient) -> None:
    for path in ("/api/v1/health", "/api/v1/ready"):
        response = client.get(path)
        assert response.status_code == 200
        assert "default-src 'self'" in response.headers["content-security-policy"]
        assert "unsafe-inline" not in response.headers["content-security-policy"]
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "DENY"
        assert response.headers["referrer-policy"] == "no-referrer"


def test_rate_limit_returns_429_with_retry_after() -> None:
    settings = Settings(_env_file=None, app_env="test", use_fakes=True, rate_limit_plan_per_min=1)
    client = TestClient(create_app(settings, Services(settings)))
    body = sample_request().model_dump(mode="json")
    first = client.post("/api/v1/plan", json=body)
    second = client.post("/api/v1/plan", json=body)
    assert first.status_code == 200
    assert second.status_code == 429
    assert int(second.headers["retry-after"]) >= 1
    assert second.json()["error"]["code"] == "RATE_LIMIT"


def test_request_size_limit(client: TestClient) -> None:
    response = client.post(
        "/api/v1/plan",
        content=b"{" + b"x" * 20_000,
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "BODY_TOO_LARGE"


def test_extra_fields_forbidden(client: TestClient) -> None:
    body = sample_request().model_dump(mode="json")
    body["profile"]["nickname"] = "nope"
    response = client.post("/api/v1/plan", json=body)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION"


def test_error_envelope_never_leaks_internals(settings: Settings, services: Services) -> None:
    app = create_app(settings, services)

    @app.get("/api/v1/boom")
    def boom() -> dict[str, str]:
        raise RuntimeError("SECRET_STACK_CANARY")

    response = TestClient(app, raise_server_exceptions=False).get("/api/v1/boom")
    assert response.status_code == 500
    text = response.text
    assert "SECRET_STACK_CANARY" not in text
    assert "Traceback" not in text
    assert response.json()["error"]["code"] == "INTERNAL"


def test_secrets_not_in_logs(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    import logging

    caplog.set_level(logging.INFO, logger="airally")
    body = sample_request().model_dump(mode="json")
    body["location"]["label"] = "CANARY-COORD-28.613945"
    client.post("/api/v1/plan", json=body)
    chat = client.post(
        "/api/v1/chat",
        json={"message": "CANARY-CHAT-PHRASE and a purifier", "pm25_now": 180, "language": "en"},
    )
    assert chat.status_code == 200
    assert "CANARY-CHAT-PHRASE" not in caplog.text
    assert "28.613945" not in caplog.text
    assert "GEMINI" not in caplog.text


def test_plan_and_air_round_trip(client: TestClient) -> None:
    air = client.get("/api/v1/air", params={"lat": 28.61, "lon": 77.21, "country": "IN"})
    assert air.status_code == 200
    assert air.json()["aqi"]["valid"] is True
    plan = client.post("/api/v1/plan", json=sample_request().model_dump(mode="json"))
    assert plan.status_code == 200
    body = plan.json()
    assert body["meta"]["narrative_source"] == "rules"
    assert body["facts"]["actions"]
    assert "not a change in city AQI" in body["facts"]["actions"][0]["impact"]["assumptions"][-1]


def test_stale_cache_served_when_upstream_down(client: TestClient, services: Services) -> None:
    assert client.get("/api/v1/air", params={"lat": 28.61, "lon": 77.21, "country": "IN"}).status_code == 200
    services.air_cache.drop_fresh((28.61, 77.21))
    services.air.fail = True  # type: ignore[attr-defined]
    response = client.get("/api/v1/air", params={"lat": 28.61, "lon": 77.21, "country": "IN"})
    assert response.status_code == 200
    assert response.json()["freshness"] == "stale"


def test_locations_and_simulate(client: TestClient) -> None:
    found = client.get("/api/v1/locations/search", params={"q": "del"})
    assert found.status_code == 200
    assert found.json()["results"][0]["country"] == "IN"
    lab = client.post(
        "/api/v1/simulate/indoor",
        json={"c_out": 180, "room_area_m2": 14, "leakiness": "average", "cadr_m3h": 200},
    )
    assert lab.status_code == 200
    assert lab.json()["estimate"] < lab.json()["baseline"]
