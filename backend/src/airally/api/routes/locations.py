"""City search."""

from fastapi import APIRouter, Depends, Query

from airally.api.deps import get_services
from airally.core.privacy import clean_text
from airally.services.runtime import Services

router = APIRouter()


@router.get("/locations/search")
async def search(
    q: str = Query(min_length=2, max_length=80),
    services: Services = Depends(get_services),
) -> dict[str, list[dict[str, str | float]]]:
    """Why: typeahead is a short cached list with control characters already removed."""
    places = await services.search(clean_text(q, 80))
    return {
        "results": [
            {"label": place.label, "lat": place.lat, "lon": place.lon, "country": place.country}
            for place in places
        ]
    }
