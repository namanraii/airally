"""Typed settings. A missing production secret fails at startup, not on the first user request."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Why: one validated object keeps secrets and tunables out of module constants."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", env_prefix="")

    app_env: Literal["development", "test", "production"] = "development"
    gemini_api_key: SecretStr | None = None
    gemini_model: str = Field(default="", description="Current Flash-class model id")
    llm_timeout_s: float = 12.0
    llm_max_output_tokens: int = 1200
    air_cache_ttl_s: int = 900
    weather_cache_ttl_s: int = 1800
    geocode_cache_ttl_s: int = 86_400
    plan_cache_ttl_s: int = 600
    stale_cache_ttl_s: int = 3 * 60 * 60
    rate_limit_plan_per_min: int = 10
    rate_limit_chat_per_min: int = 10
    rate_limit_community_per_min: int = 6
    rate_limit_read_per_min: int = 60
    max_request_bytes: int = 16_384
    trusted_proxy_hops: int = 0
    cors_origins: str = ""
    llm_breaker_threshold: int = 4
    llm_breaker_cooldown_s: float = 60.0
    http_timeout_s: float = 8.0
    http_retries: int = 2
    use_fakes: bool = False

    @model_validator(mode="after")
    def require_llm_config_in_production(self) -> "Settings":
        """Why: production must not boot into a half-configured Gemini path."""
        if self.app_env == "production" and (
            self.gemini_api_key is None or not self.gemini_model
        ):
            raise ValueError("GEMINI_API_KEY and GEMINI_MODEL are required in production")
        return self

    def cors_origin_list(self) -> list[str]:
        """Why: an empty allow-list keeps the single-container app same-origin."""
        if not self.cors_origins.strip():
            return []
        return [part.strip() for part in self.cors_origins.split(",") if part.strip()]


@lru_cache
def get_settings() -> Settings:
    """Why: one cached load so middleware and routes share the same configuration."""
    return Settings()
