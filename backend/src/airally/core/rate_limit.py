"""Per-IP token buckets. Limits are per instance; the model quota is the global backstop."""

import math
import time
from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp

from airally.config import Settings


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Why: plan and chat routes are the expensive ones, so they get a tighter bucket."""

    def __init__(self, app: ASGIApp, settings: Settings) -> None:
        super().__init__(app)
        self._settings = settings
        self._buckets: dict[tuple[str, str], _Bucket] = {}

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        """Why: static files stay unlimited, and plan or chat routes get the tighter bucket."""
        kind = _kind(request.url.path)
        if kind is None:
            return await call_next(request)
        limit = _limit(kind, self._settings)
        bucket = self._buckets.setdefault((_client_ip(request, self._settings), kind), _Bucket(limit))
        if bucket.allow():
            return await call_next(request)
        retry = bucket.retry_after()
        body: dict[str, object] = {
            "error": {
                "code": "RATE_LIMIT",
                "message": "Too many requests. Please wait and try again.",
                "details": [],
                "request_id": getattr(request.state, "request_id", "-"),
            }
        }
        response = JSONResponse(status_code=429, content=body)
        response.headers["Retry-After"] = str(retry)
        return response


class _Bucket:
    def __init__(self, per_minute: int) -> None:
        self.capacity = max(per_minute, 1)
        self.tokens = float(self.capacity)
        self.updated = time.monotonic()

    def allow(self) -> bool:
        """Why: a refill over time is fairer than a hard counter that resets on the minute."""
        now = time.monotonic()
        elapsed = now - self.updated
        self.updated = now
        self.tokens = min(self.capacity, self.tokens + elapsed * (self.capacity / 60))
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False

    def retry_after(self) -> int:
        """Why: the client needs a wait hint instead of a bare 429."""
        missing = max(1 - self.tokens, 0)
        return max(1, math.ceil(missing * 60 / self.capacity))


def _kind(path: str) -> str | None:
    if path.endswith("/plan") or path.endswith("/chat") or path.endswith("/community-brief"):
        return "llm"
    if "/api/" in path:
        return "read"
    return None


def _limit(kind: str, settings: Settings) -> int:
    if kind == "llm":
        return settings.rate_limit_plan_per_min
    return settings.rate_limit_read_per_min


def _client_ip(request: Request, settings: Settings) -> str:
    if settings.trusted_proxy_hops > 0:
        forwarded = request.headers.get("x-forwarded-for", "")
        parts = [part.strip() for part in forwarded.split(",") if part.strip()]
        if len(parts) >= settings.trusted_proxy_hops:
            return parts[-settings.trusted_proxy_hops]
    return request.client.host if request.client else "local"
