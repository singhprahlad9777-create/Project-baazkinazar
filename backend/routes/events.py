"""Safety event and review endpoints."""

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from backend.schemas.events import (
    SafetyEventResponse,
    EventListResponse,
    ReviewRequest,
    ReviewResponse,
    StatsResponse,
)
from backend.services.event_service import EventService

router = APIRouter(tags=["events"])


def _to_response(event) -> SafetyEventResponse:
    return SafetyEventResponse(
        id=event.id,
        camera_id=event.camera_id,
        event_type=event.event_type,
        severity=event.severity,
        status=event.status,
        confidence=event.confidence,
        description=event.description,
        rule_id=event.rule_id,
        evidence_path=event.evidence_path,
        first_seen_at=event.first_seen_at,
        last_seen_at=event.last_seen_at,
        duration_seconds=event.duration_seconds,
        review_status=event.review_status,
        track_id=event.track_id,
        created_at=event.created_at,
    )


@router.get("/events", response_model=EventListResponse)
def list_events(
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    event_type: Optional[str] = None,
    severity: Optional[str] = None,
    status: Optional[str] = None,
    review_status: Optional[str] = None,
    camera_id: Optional[str] = None,
):
    service = EventService()
    events, total = service.list_events(
        limit=limit,
        offset=offset,
        event_type=event_type,
        severity=severity,
        status=status,
        review_status=review_status,
        camera_id=camera_id,
    )
    return EventListResponse(
        events=[_to_response(e) for e in events],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/events/{event_id}", response_model=SafetyEventResponse)
def get_event(event_id: str):
    service = EventService()
    event = service.get_event(event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return _to_response(event)


@router.post("/events/{event_id}/review", response_model=ReviewResponse)
def review_event(event_id: str, body: ReviewRequest):
    allowed = {"confirmed", "false_positive", "needs_investigation"}
    if body.review_decision not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"review_decision must be one of: {sorted(allowed)}",
        )

    service = EventService()
    review = service.review_event(
        event_id=event_id,
        decision=body.review_decision,
        notes=body.notes,
        reviewer=body.reviewer_reference,
    )
    if review is None:
        raise HTTPException(status_code=404, detail="Event not found")

    return ReviewResponse(
        id=review.id,
        event_id=review.event_id,
        reviewer_reference=review.reviewer_reference,
        review_decision=review.review_decision,
        notes=review.notes,
        reviewed_at=review.reviewed_at,
    )


@router.get("/stats", response_model=StatsResponse)
def get_stats():
    service = EventService()
    stats = service.get_stats()
    return StatsResponse(**stats)
