"""Tests for event manager deduplication and lifecycle."""

import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))

from database.connection import DatabaseConnection
from database.models import Camera
from database.repository import CameraRepository
import database.connection as conn_mod
from safety.event_manager import EventManager
from safety.rule_engine import SafetyEvaluation


def _setup(db_path):
    conn_mod._db = DatabaseConnection(db_path)
    CameraRepository().save_camera(Camera(
        id="cam_default", name="Test Cam", source_reference="0"
    ))


def test_event_creation_and_dedup():
    with tempfile.TemporaryDirectory() as td:
        _setup(Path(td) / "events.db")

        manager = EventManager(camera_id="cam_default")

        evaluation = SafetyEvaluation(
            triggered=True,
            event_type="crowding",
            severity="warning",
            confidence=0.8,
            description="4 persons detected",
            rule_id="rule_crowding",
            track_id=None,
            evidence_needed=False,
            recommended_action="Review feed",
        )

        created = manager.process_evaluations([evaluation])
        assert len(created) == 1

        created2 = manager.process_evaluations([evaluation])
        assert len(created2) == 0
        assert len(manager.get_active_events()) == 1


def test_different_tracks_create_separate_events():
    with tempfile.TemporaryDirectory() as td:
        _setup(Path(td) / "events2.db")

        manager = EventManager(camera_id="cam_default")

        e1 = SafetyEvaluation(
            triggered=True,
            event_type="restricted_zone",
            severity="critical",
            confidence=0.9,
            description="Track 1 in zone",
            rule_id="rule_zone",
            track_id=1,
            evidence_needed=False,
        )
        e2 = SafetyEvaluation(
            triggered=True,
            event_type="restricted_zone",
            severity="critical",
            confidence=0.9,
            description="Track 2 in zone",
            rule_id="rule_zone",
            track_id=2,
            evidence_needed=False,
        )

        manager.process_evaluations([e1, e2])
        assert len(manager.get_active_events()) == 2
