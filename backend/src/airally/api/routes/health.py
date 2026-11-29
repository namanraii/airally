"""Liveness and readiness. Readiness does not call external APIs."""

from fastapi import APIRouter

from airally.knowledge.loader import load_knowledge

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    """Why: liveness must stay cheap so a platform probe cannot overload the app."""
    return {"status": "ok"}


@router.get("/ready")
def ready() -> dict[str, str]:
    """Why: readiness means the knowledge base parsed, not that a vendor is reachable."""
    load_knowledge()
    return {"status": "ready"}
