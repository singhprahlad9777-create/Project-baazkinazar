"""
Baaz Ki Nazar — Event Manager

Coordinates between the safety rule engine, video processor, and database.
Manages event lifecycle: creation, deduplication, persistence, and resolution.
"""

import logging
import time
from typing import Optional

from database.models import SafetyEvent
from database.repository import EventRepository
from safety.rule_engine import SafetyEvaluation
from vision.detector import Detection
from vision.tracker import ObjectTracker

logger = logging.getLogger(__name__)


class EventManager:
    """Manages safety event lifecycle."""

    def __init__(self, camera_id: str = "cam_default"):
        self.camera_id = camera_id
        self.repository = EventRepository()
        self._active_events: dict[str, SafetyEvent] = {}  # event_key -> event
        self._save_evidence_fn = None  # Set by VideoProcessor

    def set_evidence_callback(self, callback):
        """Set callback to save evidence frames. 
        
        The callback should accept (frame, event_id) and return filepath.
        """
        self._save_evidence_fn = callback

    def process_evaluations(
        self,
        evaluations: list[SafetyEvaluation],
        frame=None,
    ) -> list[SafetyEvent]:
        """Process safety evaluations into events.
        
        Handles event creation, deduplication, evidence capture, 
        and database persistence.
        
        Args:
            evaluations: List of triggered safety evaluations
            frame: Current frame for evidence capture
            
        Returns:
            List of newly created or updated events
        """
        new_events = []
        current_time = time.time()

        for eval_result in evaluations:
            if not eval_result.triggered:
                continue

            # Generate event key for deduplication
            event_key = self._make_event_key(eval_result)

            if event_key in self._active_events:
                # Update existing event
                event = self._active_events[event_key]
                event.last_seen_at = self._timestamp()
                first_seen = self._parse_timestamp(event.first_seen_at)
                if first_seen:
                    event.duration_seconds = current_time - first_seen
                event.confidence = max(event.confidence, eval_result.confidence)
                self.repository.update_event(event)
            else:
                # Create new event
                event = SafetyEvent(
                    camera_id=self.camera_id,
                    event_type=eval_result.event_type,
                    severity=eval_result.severity,
                    confidence=eval_result.confidence,
                    description=eval_result.description,
                    rule_id=eval_result.rule_id,
                    track_id=eval_result.track_id,
                )

                # Save evidence frame
                if eval_result.evidence_needed and self._save_evidence_fn and frame is not None:
                    try:
                        evidence_path = self._save_evidence_fn(frame, event.id)
                        event.evidence_path = evidence_path
                    except Exception as e:
                        logger.error(f"Failed to save evidence: {e}")

                # Persist to database
                self.repository.save_event(event)
                self._active_events[event_key] = event
                new_events.append(event)

                logger.info(
                    f"New safety event: [{event.severity.upper()}] "
                    f"{event.event_type} - {event.description[:80]}"
                )

        # Expire old active events
        self._expire_stale_events(current_time)

        return new_events

    def get_active_events(self) -> list[SafetyEvent]:
        """Get currently active events."""
        return list(self._active_events.values())

    def get_all_events(self, **filters) -> list[SafetyEvent]:
        """Get events from database with optional filters."""
        return self.repository.get_events(**filters)

    def get_event(self, event_id: str) -> Optional[SafetyEvent]:
        """Get a specific event by ID."""
        return self.repository.get_event(event_id)

    def get_event_counts(self) -> dict:
        """Get event count statistics."""
        return {
            "total": self.repository.get_event_count(),
            "active": self.repository.get_event_count(status="active"),
            "warnings": self.repository.get_event_count(severity="warning"),
            "critical": self.repository.get_event_count(severity="critical"),
            "pending_review": self.repository.get_event_count(
                status="active"
            ),
        }

    def resolve_event(self, event_id: str):
        """Resolve an active event."""
        self.repository.resolve_event(event_id)
        # Remove from active events
        keys_to_remove = [
            key for key, evt in self._active_events.items()
            if evt.id == event_id
        ]
        for key in keys_to_remove:
            del self._active_events[key]

    def _make_event_key(self, evaluation: SafetyEvaluation) -> str:
        """Generate a unique key for event deduplication."""
        track_part = f"_t{evaluation.track_id}" if evaluation.track_id is not None else ""
        return f"{evaluation.event_type}{track_part}_{evaluation.rule_id}"

    def _expire_stale_events(self, current_time: float, max_age: float = 300.0):
        """Expire events that haven't been updated recently."""
        stale_keys = []
        for key, event in self._active_events.items():
            last_seen = self._parse_timestamp(event.last_seen_at)
            if last_seen and (current_time - last_seen) > max_age:
                event.status = "expired"
                self.repository.update_event(event)
                stale_keys.append(key)

        for key in stale_keys:
            del self._active_events[key]

    @staticmethod
    def _timestamp() -> str:
        """Return current UTC timestamp as ISO string."""
        from datetime import datetime
        return datetime.now().isoformat()

    @staticmethod
    def _parse_timestamp(ts: str) -> Optional[float]:
        """Parse an ISO timestamp string to Unix time."""
        try:
            from datetime import datetime
            dt = datetime.fromisoformat(ts)
            return dt.timestamp()
        except (ValueError, TypeError):
            return None
