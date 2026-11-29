"""Personalised plan."""

from fastapi import APIRouter, Depends

from airally.api.deps import get_services
from airally.services.contracts import PlanRequest, PlanResponse
from airally.services.runtime import Services

router = APIRouter()


@router.post("/plan", response_model=PlanResponse)
async def plan(body: PlanRequest, services: Services = Depends(get_services)) -> PlanResponse:
    """Why: the plan is the product, so this route only validates and delegates."""
    return await services.plan(body)
