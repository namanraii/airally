"""Community brief."""

from fastapi import APIRouter, Depends

from airally.api.deps import get_services
from airally.services.community import CommunityBrief, build_brief
from airally.services.contracts import CommunityRequest
from airally.services.runtime import Services

router = APIRouter()


@router.post("/community-brief", response_model=CommunityBrief)
async def community_brief(
    body: CommunityRequest,
    services: Services = Depends(get_services),
) -> CommunityBrief:
    """Why: communities get a one-page advisory built from the same engine as a household plan."""
    return await build_brief(services, body)
