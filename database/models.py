"""
Baaz Ki Nazar — Database Models

SQLite schema definitions using dataclasses for type safety.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import uuid


def generate_id() -> str:
    """Generate a unique identifier."""
    return str(uuid.uuid4())[:8]


@dataclass
class User:
    id: str = field(default_factory=generate_id)
    username: str = ""
    email: str = ""
    password_hash: str = ""
    role: str = "operator"  # operator, maintainer
    is_active: bool = True
    created_at: str = field(
        default_factory=lambda: datetime.now().isoformat()
    )
    last_login: Optional[str] = None


@dataclass
class Camera:
    id: str = field(default_factory=generate_id)
    name: str = "Default Camera"
    source_type: str = "webcam"  # webcam, file, rtsp
    source_reference: str = "0"
    enabled: bool = True
    created_at: str = field(
        default_factory=lambda: datetime.now().isoformat()
    )


@dataclass
class SafetyEvent:
    id: str = field(default_factory=generate_id)
    camera_id: str = ""
    event_type: str = ""  # restricted_zone, ppe_missing, fall_detected, fire_detected, inactivity
    severity: str = "warning"  # warning, critical
    status: str = "active"  # active, resolved, expired
    confidence: float = 0.0
    description: str = ""
    rule_id: str = ""
    evidence_path: str = ""
    first_seen_at: str = field(
        default_factory=lambda: datetime.now().isoformat()
    )
    last_seen_at: str = field(
        default_factory=lambda: datetime.now().isoformat()
    )
    duration_seconds: float = 0.0
    review_status: str = "pending"  # pending, confirmed, false_positive, reviewed
    track_id: Optional[int] = None
    created_at: str = field(
        default_factory=lambda: datetime.now().isoformat()
    )


@dataclass
class SafetyRule:
    id: str = field(default_factory=generate_id)
    name: str = ""
    event_type: str = ""
    enabled: bool = True
    description: str = ""
    min_confidence: float = 0.5
    min_duration: float = 2.0
    cooldown: float = 30.0
    severity: str = "warning"
    configuration: str = "{}"  # JSON string for rule-specific config
    created_at: str = field(
        default_factory=lambda: datetime.now().isoformat()
    )
    updated_at: str = field(
        default_factory=lambda: datetime.now().isoformat()
    )


@dataclass
class EventReview:
    id: str = field(default_factory=generate_id)
    event_id: str = ""
    reviewer_reference: str = "supervisor"
    review_decision: str = ""  # confirmed, false_positive, needs_investigation
    notes: str = ""
    reviewed_at: str = field(
        default_factory=lambda: datetime.now().isoformat()
    )
