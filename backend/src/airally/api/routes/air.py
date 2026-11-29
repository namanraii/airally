"""Fast air snapshot. No language model."""

import hashlib

from fastapi import APIRouter, Depends, Query, Request, Response

from airally.api.deps import get_services
from airally.services.contracts import AirResponse
from airally.services.engine import choose_scale
from airally.services.runtime import Services

router = APIRouter()


@router.get("/air", response_model=AirResponse)
async def air(
    request: Request,
    response: Response,
    lat: float = Query(ge=-90, le=90),
    lon: float = Query(ge=-180, le=180),
    scale: str | None = Query(default=None, pattern="^(naqi_in|us_epa)$"),
    country: str = Query(default="", max_length=2),
    services: Services = Depends(get_services),
) -> Response:
    """Why: repeat views of the same cell should be cheap, so the response carries an ETag."""
    chosen = choose_scale(country, scale if scale in {"naqi_in", "us_epa"} else None)
    payload = await services.air_view(lat, lon, chosen)
    body = payload.model_dump_json().encode()
    tag = hashlib.sha256(body).hexdigest()
    headers = {"ETag": tag, "Cache-Control": "private, max-age=900"}
    if request.headers.get("if-none-match") == tag:
        return Response(status_code=304, headers=headers)
    return Response(content=body, media_type="application/json", headers=headers)
