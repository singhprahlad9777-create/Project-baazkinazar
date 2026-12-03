"""Safety rules endpoints."""

from fastapi import APIRouter
from pydantic import BaseModel

from backend.services.monitoring_service import get_monitoring_service
from database.repository import RuleRepository

router = APIRouter(prefix="/rules", tags=["rules"])


class RuleResponse(BaseModel):
    id: str
    name: str
    event_type: str
    enabled: bool
    description: str
    min_confidence: float
    min_duration: float
    cooldown: float
    severity: str


class RuleToggleRequest(BaseModel):
    enabled: bool


@router.get("", response_model=list[RuleResponse])
def list_rules():
    repo = RuleRepository()
    rules = repo.get_rules()
    return [
        RuleResponse(
            id=r.id,
            name=r.name,
            event_type=r.event_type,
            enabled=r.enabled,
            description=r.description,
            min_confidence=r.min_confidence,
            min_duration=r.min_duration,
            cooldown=r.cooldown,
            severity=r.severity,
        )
        for r in rules
    ]


@router.get("/engine")
def engine_rules():
    """Return in-memory rule engine state."""
    service = get_monitoring_service()
    return service.rule_engine.get_all_rules()
