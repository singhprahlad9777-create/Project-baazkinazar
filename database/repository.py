"""
Baaz Ki Nazar — Database Repository

Data access layer for CRUD operations on safety events, cameras, rules, and reviews.
"""

import logging
from typing import Optional
from datetime import datetime

from database.connection import get_database
from database.models import SafetyEvent, Camera, SafetyRule, EventReview

logger = logging.getLogger(__name__)


class EventRepository:
    """Repository for safety event persistence."""

    def __init__(self):
        self.db = get_database()

    def save_event(self, event: SafetyEvent) -> SafetyEvent:
        """Persist a safety event to the database."""
        with self.db.get_connection() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO safety_events
                   (id, camera_id, event_type, severity, status, confidence,
                    description, rule_id, evidence_path, first_seen_at,
                    last_seen_at, duration_seconds, review_status, track_id, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (event.id, event.camera_id, event.event_type, event.severity,
                 event.status, event.confidence, event.description,
                 event.rule_id, event.evidence_path, event.first_seen_at,
                 event.last_seen_at, event.duration_seconds,
                 event.review_status, event.track_id, event.created_at)
            )
        logger.info(f"Saved event {event.id}: {event.event_type} ({event.severity})")
        return event

    def update_event(self, event: SafetyEvent) -> SafetyEvent:
        """Update an existing safety event."""
        with self.db.get_connection() as conn:
            conn.execute(
                """UPDATE safety_events
                   SET last_seen_at=?, duration_seconds=?, status=?,
                       confidence=?, review_status=?
                   WHERE id=?""",
                (event.last_seen_at, event.duration_seconds, event.status,
                 event.confidence, event.review_status, event.id)
            )
        return event

    def get_event(self, event_id: str) -> Optional[SafetyEvent]:
        """Retrieve a single event by ID."""
        with self.db.get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM safety_events WHERE id=?", (event_id,)
            ).fetchone()
            if row:
                return self._row_to_event(row)
        return None

    def get_events(
        self,
        limit: int = 100,
        offset: int = 0,
        event_type: Optional[str] = None,
        severity: Optional[str] = None,
        status: Optional[str] = None,
        review_status: Optional[str] = None,
        camera_id: Optional[str] = None,
    ) -> list[SafetyEvent]:
        """Retrieve events with optional filters."""
        query = "SELECT * FROM safety_events WHERE 1=1"
        params: list = []

        if event_type:
            query += " AND event_type=?"
            params.append(event_type)
        if severity:
            query += " AND severity=?"
            params.append(severity)
        if status:
            query += " AND status=?"
            params.append(status)
        if review_status:
            query += " AND review_status=?"
            params.append(review_status)
        if camera_id:
            query += " AND camera_id=?"
            params.append(camera_id)

        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with self.db.get_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [self._row_to_event(row) for row in rows]

    def get_active_events(self) -> list[SafetyEvent]:
        """Get all active (non-resolved) events."""
        return self.get_events(status="active", limit=500)

    def get_event_count(
        self,
        severity: Optional[str] = None,
        status: Optional[str] = None,
    ) -> int:
        """Count events with optional filters."""
        query = "SELECT COUNT(*) FROM safety_events WHERE 1=1"
        params: list = []
        if severity:
            query += " AND severity=?"
            params.append(severity)
        if status:
            query += " AND status=?"
            params.append(status)
        with self.db.get_connection() as conn:
            row = conn.execute(query, params).fetchone()
            return row[0] if row else 0

    def resolve_event(self, event_id: str) -> bool:
        """Mark an event as resolved."""
        with self.db.get_connection() as conn:
            conn.execute(
                "UPDATE safety_events SET status='resolved' WHERE id=?",
                (event_id,)
            )
        return True

    def _row_to_event(self, row) -> SafetyEvent:
        """Convert a database row to a SafetyEvent."""
        return SafetyEvent(
            id=row["id"],
            camera_id=row["camera_id"],
            event_type=row["event_type"],
            severity=row["severity"],
            status=row["status"],
            confidence=row["confidence"],
            description=row["description"],
            rule_id=row["rule_id"],
            evidence_path=row["evidence_path"],
            first_seen_at=row["first_seen_at"],
            last_seen_at=row["last_seen_at"],
            duration_seconds=row["duration_seconds"],
            review_status=row["review_status"],
            track_id=row["track_id"],
            created_at=row["created_at"],
        )


class CameraRepository:
    """Repository for camera configuration."""

    def __init__(self):
        self.db = get_database()

    def save_camera(self, camera: Camera) -> Camera:
        """Persist a camera configuration."""
        with self.db.get_connection() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO cameras
                   (id, name, source_type, source_reference, enabled, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (camera.id, camera.name, camera.source_type,
                 camera.source_reference, int(camera.enabled), camera.created_at)
            )
        return camera

    def get_cameras(self) -> list[Camera]:
        """Get all configured cameras."""
        with self.db.get_connection() as conn:
            rows = conn.execute("SELECT * FROM cameras").fetchall()
            return [Camera(
                id=r["id"], name=r["name"],
                source_type=r["source_type"],
                source_reference=r["source_reference"],
                enabled=bool(r["enabled"]),
                created_at=r["created_at"],
            ) for r in rows]

    def get_camera(self, camera_id: str) -> Optional[Camera]:
        """Get a camera by ID."""
        with self.db.get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM cameras WHERE id=?", (camera_id,)
            ).fetchone()
            if row:
                return Camera(
                    id=row["id"], name=row["name"],
                    source_type=row["source_type"],
                    source_reference=row["source_reference"],
                    enabled=bool(row["enabled"]),
                    created_at=row["created_at"],
                )
        return None


class RuleRepository:
    """Repository for safety rules."""

    def __init__(self):
        self.db = get_database()

    def save_rule(self, rule: SafetyRule) -> SafetyRule:
        """Persist a safety rule."""
        with self.db.get_connection() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO safety_rules
                   (id, name, event_type, enabled, description, min_confidence,
                    min_duration, cooldown, severity, configuration,
                    created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (rule.id, rule.name, rule.event_type, int(rule.enabled),
                 rule.description, rule.min_confidence, rule.min_duration,
                 rule.cooldown, rule.severity, rule.configuration,
                 rule.created_at, rule.updated_at)
            )
        return rule

    def get_rules(self, enabled_only: bool = False) -> list[SafetyRule]:
        """Get all safety rules."""
        query = "SELECT * FROM safety_rules"
        if enabled_only:
            query += " WHERE enabled=1"
        with self.db.get_connection() as conn:
            rows = conn.execute(query).fetchall()
            return [SafetyRule(
                id=r["id"], name=r["name"], event_type=r["event_type"],
                enabled=bool(r["enabled"]), description=r["description"],
                min_confidence=r["min_confidence"],
                min_duration=r["min_duration"],
                cooldown=r["cooldown"], severity=r["severity"],
                configuration=r["configuration"],
                created_at=r["created_at"], updated_at=r["updated_at"],
            ) for r in rows]

    def get_rule(self, rule_id: str) -> Optional[SafetyRule]:
        """Get a rule by ID."""
        with self.db.get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM safety_rules WHERE id=?", (rule_id,)
            ).fetchone()
            if row:
                return SafetyRule(
                    id=row["id"], name=row["name"],
                    event_type=row["event_type"],
                    enabled=bool(row["enabled"]),
                    description=row["description"],
                    min_confidence=row["min_confidence"],
                    min_duration=row["min_duration"],
                    cooldown=row["cooldown"],
                    severity=row["severity"],
                    configuration=row["configuration"],
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                )
        return None


class ReviewRepository:
    """Repository for event reviews."""

    def __init__(self):
        self.db = get_database()

    def save_review(self, review: EventReview) -> EventReview:
        """Save an event review and update the event's review status."""
        with self.db.get_connection() as conn:
            conn.execute(
                """INSERT INTO event_reviews
                   (id, event_id, reviewer_reference, review_decision,
                    notes, reviewed_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (review.id, review.event_id, review.reviewer_reference,
                 review.review_decision, review.notes, review.reviewed_at)
            )
            # Also update the event's review status
            conn.execute(
                "UPDATE safety_events SET review_status=? WHERE id=?",
                (review.review_decision, review.event_id)
            )
        logger.info(
            f"Review {review.id} saved for event {review.event_id}: "
            f"{review.review_decision}"
        )
        return review

    def get_reviews_for_event(self, event_id: str) -> list[EventReview]:
        """Get all reviews for an event."""
        with self.db.get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM event_reviews WHERE event_id=? ORDER BY reviewed_at DESC",
                (event_id,)
            ).fetchall()
            return [EventReview(
                id=r["id"], event_id=r["event_id"],
                reviewer_reference=r["reviewer_reference"],
                review_decision=r["review_decision"],
                notes=r["notes"], reviewed_at=r["reviewed_at"],
            ) for r in rows]
