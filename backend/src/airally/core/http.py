"""Outbound HTTP with a timeout, jittered retries, and a circuit breaker."""

import asyncio
import random
from typing import Any

import httpx


class UpstreamError(Exception):
    """Why: callers see one error type and never an upstream body or URL."""


class ResilientClient:
    """Why: every external call shares pooling, limits, and the same failure policy."""

    def __init__(self, *, timeout_s: float = 8.0, retries: int = 2, backoff_s: float = 0.05) -> None:
        self._client = httpx.AsyncClient(timeout=timeout_s, headers={"User-Agent": "AirAlly/1.0"})
        self._retries = retries
        self._backoff_s = backoff_s
        self._failures = 0
        self._open_until = 0.0
        self._threshold = 5
        self._cooldown_s = 30.0
        self.calls = 0

    async def get_json(self, url: str, params: dict[str, str]) -> dict[str, Any]:
        """Why: providers need JSON that has already survived status and shape checks."""
        self._ensure_closed()
        last: Exception | None = None
        for attempt in range(self._retries + 1):
            try:
                return await self._once(url, params)
            except (httpx.HTTPError, UpstreamError, OSError, TimeoutError, ValueError) as exc:
                last = exc
                self._failures += 1
                if self._failures >= self._threshold:
                    self._open_until = asyncio.get_running_loop().time() + self._cooldown_s
                if attempt < self._retries:
                    await asyncio.sleep(self._backoff_s * (2**attempt) + random.random() * self._backoff_s)
        raise UpstreamError("upstream_failed") from last

    async def _once(self, url: str, params: dict[str, str]) -> dict[str, Any]:
        self.calls += 1
        response = await self._client.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict):
            raise UpstreamError("bad_shape")
        self._failures = 0
        return data

    def _ensure_closed(self) -> None:
        if self._open_until and asyncio.get_running_loop().time() < self._open_until:
            raise UpstreamError("circuit_open")
        if self._open_until:
            self._open_until = 0.0
            self._failures = 0

    async def aclose(self) -> None:
        """Why: the shared client holds sockets that the process should close on shutdown."""
        await self._client.aclose()
