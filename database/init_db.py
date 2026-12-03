"""
Baaz Ki Nazar — Database Initialization

Seeds default camera and safety rules on first run.
"""

import logging

from database.connection import get_database
from database.models import Camera, SafetyRule
from database.repository import CameraRepository, RuleRepository

logger = logging.getLogger(__name__)


def init_database(db_path=None):
    """Initialize database schema and seed default data."""
    db = get_database(db_path)
    _seed_default_camera()
    _seed_default_rules()
    logger.info("Database initialization complete")
    return db


def _seed_default_camera():
    """Create default webcam camera if none exist."""
    repo = CameraRepository()
    cameras = repo.get_cameras()
    if cameras:
        return

    camera = Camera(
        id="cam_default",
        name="Factory Floor Cam 1",
        source_type="webcam",
        source_reference="0",
        enabled=True,
    )
    repo.save_camera(camera)
    logger.info("Seeded default camera: cam_default")


def _seed_default_rules():
    """Create default safety rules if none exist."""
    repo = RuleRepository()
    existing = repo.get_rules()
    if existing:
        return

    defaults = [
        SafetyRule(
            id="rule_zone",
            name="Restricted Zone Entry",
            event_type="restricted_zone",
            enabled=True,
            description="Person detected in a restricted zone",
            min_confidence=0.5,
            min_duration=2.0,
            cooldown=30.0,
            severity="critical",
        ),
        SafetyRule(
            id="rule_inactivity",
            name="Worker Inactivity",
            event_type="inactivity",
            enabled=True,
            description="Worker stationary for extended period",
            min_confidence=0.4,
            min_duration=60.0,
            cooldown=120.0,
            severity="warning",
        ),
        SafetyRule(
            id="rule_crowding",
            name="Area Crowding",
            event_type="crowding",
            enabled=True,
            description="Unusual number of persons in view",
            min_confidence=0.5,
            min_duration=5.0,
            cooldown=60.0,
            severity="warning",
            configuration='{"max_persons": 5}',
        ),
        SafetyRule(
            id="rule_ppe",
            name="PPE Violation",
            event_type="ppe_missing",
            enabled=False,
            description="Required PPE not detected (needs trained model)",
            min_confidence=0.55,
            min_duration=3.0,
            cooldown=60.0,
            severity="warning",
        ),
        SafetyRule(
            id="rule_fall",
            name="Possible Fall Detection",
            event_type="fall_detected",
            enabled=False,
            description="Possible worker fall (needs trained model)",
            min_confidence=0.6,
            min_duration=3.0,
            cooldown=60.0,
            severity="critical",
        ),
        SafetyRule(
            id="rule_fire",
            name="Fire/Smoke Detection",
            event_type="fire_smoke",
            enabled=False,
            description="Possible fire or smoke (needs trained model)",
            min_confidence=0.6,
            min_duration=2.0,
            cooldown=30.0,
            severity="critical",
        ),
    ]

    for rule in defaults:
        repo.save_rule(rule)

    logger.info(f"Seeded {len(defaults)} default safety rules")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    init_database()
    print("Database initialized successfully")
