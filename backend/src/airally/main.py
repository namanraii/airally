"""Application factory. Middleware order is part of the security design."""

import time
import uuid
from collections.abc import Awaitable, Callable
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp

from airally.api.errors import register_errors
from airally.api.routes import air, chat, community, health, locations, plan, simulate
from airally.config import Settings, get_settings
from airally.core.logging import configure_logging, get_logger
from airally.core.rate_limit import RateLimitMiddleware
from airally.core.security_headers import SecurityHeadersMiddleware
from airally.services.runtime import Services, build_services

_logger = get_logger()


def create_app(settings: Settings | None = None, services: Services | None = None) -> FastAPI:
    """Why: tests build an app with fakes, and the server builds one from the environment."""
    configure_logging()
    current = settings or get_settings()
    app = FastAPI(title="AirAlly", version="1.0.0", docs_url="/api/docs", redoc_url=None)
    app.state.services = services or build_services(current)
    register_errors(app)
    _routes(app)
    _mount_static(app)
    if current.cors_origin_list():
        app.add_middleware(
            CORSMiddleware,
            allow_origins=current.cors_origin_list(),
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type"],
        )
    app.add_middleware(GZipMiddleware, minimum_size=256)
    app.add_middleware(RateLimitMiddleware, settings=current)
    app.add_middleware(BodyLimitMiddleware, max_bytes=current.max_request_bytes)
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    return app


def _routes(app: FastAPI) -> None:
    app.include_router(health.router, prefix="/api/v1")
    app.include_router(locations.router, prefix="/api/v1")
    app.include_router(air.router, prefix="/api/v1")
    app.include_router(plan.router, prefix="/api/v1")
    app.include_router(simulate.router, prefix="/api/v1")
    app.include_router(chat.router, prefix="/api/v1")
    app.include_router(community.router, prefix="/api/v1")


def _mount_static(app: FastAPI) -> None:
    static = Path("static")
    if static.exists():
        app.mount("/", StaticFiles(directory=static, html=True), name="static")


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Why: logs need a request id, a path, and a latency, and nothing about the person."""

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        """Why: the id is minted here so later logs and the error envelope share it."""
        request.state.request_id = uuid.uuid4().hex[:16]
        started = time.monotonic()
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        _logger.info(
            "request",
            extra={
                "request_id": request.state.request_id,
                "route": request.url.path,
                "status": response.status_code,
                "latency_ms": int((time.monotonic() - started) * 1000),
                "event": "request",
            },
        )
        return response


class BodyLimitMiddleware(BaseHTTPMiddleware):
    """Why: a huge body is rejected before it is parsed into a profile."""

    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        super().__init__(app)
        self._max_bytes = max_bytes

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        """Why: the limit is applied before the body is read, so a large payload is never parsed."""
        length = request.headers.get("content-length")
        if length and length.isdigit() and int(length) > self._max_bytes:
            return JSONResponse(
                status_code=413,
                content={
                    "error": {
                        "code": "BODY_TOO_LARGE",
                        "message": "Request is too large.",
                        "details": [],
                        "request_id": getattr(request.state, "request_id", "-"),
                    }
                },
            )
        return await call_next(request)


app = create_app()
