"""One error envelope for every failure."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from airally.core.errors import AppError

_SUGGESTIONS = {
    "main_room_area_m2": "Enter a room size between 4 and 80 m².",
    "lat": "Enter a latitude between -90 and 90.",
    "lon": "Enter a longitude between -180 and 180.",
    "household": "Add between 1 and 8 household members.",
}


def register_errors(app: FastAPI) -> None:
    """Why: every error uses the same envelope and never includes a traceback."""

    @app.exception_handler(AppError)
    async def app_error(request: Request, exc: AppError) -> JSONResponse:
        """Why: a known failure keeps its code and never grows a stack trace."""
        return _body(exc.status, exc.code, exc.message, _request_id(request), exc.details)

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
        """Why: a bad field gets a short hint instead of Pydantic's raw error list."""
        details = [_detail(err) for err in exc.errors()]
        return _body(422, "VALIDATION", "Check the highlighted fields.", _request_id(request), details)

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception) -> JSONResponse:
        """Why: an unexpected error stays a generic 500, with the request id as the only detail."""
        del exc
        return _body(500, "INTERNAL", "Something went wrong.", _request_id(request), [])


def _body(status: int, code: str, message: str, request_id: str, details: list[dict[str, str]]) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"error": {"code": code, "message": message, "details": details, "request_id": request_id}},
    )


def _detail(err: dict[str, object]) -> dict[str, str]:
    loc = err.get("loc", ())
    parts = [str(part) for part in loc] if isinstance(loc, tuple) else []
    field = ".".join(parts)
    leaf = parts[-1] if parts else ""
    return {"field": field, "message": _SUGGESTIONS.get(leaf, "Check this value.")}


def _request_id(request: Request) -> str:
    return str(getattr(request.state, "request_id", "-"))
