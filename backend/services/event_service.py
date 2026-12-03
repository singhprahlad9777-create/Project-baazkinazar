"""
Baaz Ki Nazar — Event Service

Business logic for event retrieval and review.
"""

from typing import Optional

from database.models import EventReview, SafetyEvent
from database.repository import EventRepository, ReviewRepository
from backend.services.monitoring_service import get_monitoring_service


class EventService:
    """Service layer for safety events."""

    def __init__(self):
        self.event_repo = EventRepository()
        self.review_repo = ReviewRepository()

    def list_events(
        self,
        limit: int = 50,
        offset: int = 0,
        event_type: Optional[str] = None,
        severity: Optional[str] = None,
        status: Optional[str] = None,
        review_status: Optional[str] = None,
        camera_id: Optional[str] = None,
    ) -> tuple[list[SafetyEvent], int]:
        events = self.event_repo.get_events(
            limit=limit,
            offset=offset,
            event_type=event_type,
            severity=severity,
            status=status,
            review_status=review_status,
            camera_id=camera_id,
        )
        total = self.event_repo.get_event_count(
            severity=severity,
            status=status,
        )
        return events, total

    def get_event(self, event_id: str) -> Optional[SafetyEvent]:
        return self.event_repo.get_event(event_id)

    def review_event(
        self,
        event_id: str,
        decision: str,
        notes: str = "",
        reviewer: str = "supervisor",
    ) -> Optional[EventReview]:
        event = self.event_repo.get_event(event_id)
        if event is None:
            return None

        review = EventReview(
            event_id=event_id,
            reviewer_reference=reviewer,
            review_decision=decision,
            notes=notes,
        )
        return self.review_repo.save_review(review)

    def get_stats(self) -> dict:
        monitoring = get_monitoring_service()
        status = monitoring.get_status()
        return {
            "total_events": self.event_repo.get_event_count(),
            "active_events": self.event_repo.get_event_count(status="active"),
            "warnings": self.event_repo.get_event_count(severity="warning"),
            "critical": self.event_repo.get_event_count(severity="critical"),
            "pending_review": self.event_repo.get_event_count(status="active"),
            "safety_status": status.get("safety_status", "safe"),
            "monitoring_active": monitoring.is_running,
        }
