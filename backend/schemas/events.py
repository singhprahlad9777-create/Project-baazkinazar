"""Pydantic schemas for safety events and reviews."""

from typing import Optional
from pydantic import BaseModel, Field


class SafetyEventResponse(BaseModel):
    id: str
    camera_id: str
    event_type: str
    severity: str
    status: str
    confidence: float
    description: str
    rule_id: str
    evidence_path: str
    first_seen_at: str
    last_seen_at: str
    duration_seconds: float
    review_status: str
    track_id: Optional[int] = None
    created_at: str


class EventListResponse(BaseModel):
    events: list[SafetyEventResponse]
    total: int
    limit: int
    offset: int


class ReviewRequest(BaseModel):
    review_decision: str = Field(
        ...,
        description="confirmed | false_positive | needs_investigation",
    )
    notes: str = ""
    reviewer_reference: str = "supervisor"


class ReviewResponse(BaseModel):
    id: str
    event_id: str
    reviewer_reference: str
    review_decision: str
    notes: str
    reviewed_at: str


class StatsResponse(BaseModel):
    total_events: int
    active_events: int
    warnings: int
    critical: int
    pending_review: int
    safety_status: str
    monitoring_active: bool
