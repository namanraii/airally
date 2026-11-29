"""Shared fixtures. Tests never read a developer .env or call a live model."""

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from airally.config import Settings
from airally.main import create_app
from airally.services.contracts import PlanRequest
from airally.services.runtime import Services


def sample_request(language: str = "en", country: str = "IN") -> PlanRequest:
    """Why: most API tests need one valid household rather than a hand-built dict."""
    return PlanRequest(
        location={"lat": 28.6139, "lon": 77.209, "label": "Delhi", "country": country},
        profile={
            "household": [
                {"group": "adult"},
                {"group": "infant"},
                {"group": "older_adult", "respiratory": True},
            ],
            "home_type": "apartment",
            "main_room_area_m2": 14,
            "cooking_fuel": "lpg_png",
            "heating": "none",
            "commute_mode": "two_wheeler",
            "commute_km_one_way": 8,
            "commute_days_per_week": 5,
            "usual_exercise_hour": 7,
            "budget_band": "low",
            "goals": ["exposure", "emissions"],
        },
        language=language,
    )


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        app_env="test",
        use_fakes=True,
        rate_limit_plan_per_min=30,
        rate_limit_read_per_min=60,
        max_request_bytes=16_384,
    )


@pytest.fixture
def services(settings: Settings) -> Services:
    moment = datetime(2026, 1, 15, 8, 0, tzinfo=UTC)
    return Services(settings, clock=lambda: moment)


@pytest.fixture
def client(settings: Settings, services: Services) -> TestClient:
    return TestClient(create_app(settings, services))
