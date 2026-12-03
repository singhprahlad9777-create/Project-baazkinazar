"""Unit tests for SQLite event persistence."""

import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))

from database.connection import DatabaseConnection
from database.models import SafetyEvent, Camera, EventReview
from database.repository import EventRepository, CameraRepository, ReviewRepository
import database.connection as conn_mod


def _setup_temp_db(tmp_path):
    db_path = tmp_path / "test.db"
    db = DatabaseConnection(db_path)
    conn_mod._db = db
    # Seed camera required by FK
    CameraRepository().save_camera(Camera(
        id="cam_default", name="Test Cam", source_reference="0"
    ))
    return db


def test_save_and_retrieve_event():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        _setup_temp_db(tmp)

        repo = EventRepository()
        event = SafetyEvent(
            camera_id="cam_default",
            event_type="restricted_zone",
            severity="critical",
            confidence=0.85,
            description="Test zone violation",
            rule_id="rule_zone",
        )
        repo.save_event(event)

        loaded = repo.get_event(event.id)
        assert loaded is not None
        assert loaded.event_type == "restricted_zone"
        assert loaded.severity == "critical"
        assert loaded.confidence == 0.85


def test_event_survives_reconnect():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        db_path = tmp / "persist.db"

        db1 = DatabaseConnection(db_path)
        conn_mod._db = db1
        CameraRepository().save_camera(Camera(
            id="cam_default", name="Test Cam", source_reference="0"
        ))
        repo = EventRepository()
        event = SafetyEvent(
            camera_id="cam_default",
            event_type="crowding",
            severity="warning",
            description="Too many people",
        )
        repo.save_event(event)
        event_id = event.id

        conn_mod._db = None
        db2 = DatabaseConnection(db_path)
        conn_mod._db = db2
        repo2 = EventRepository()
        loaded = repo2.get_event(event_id)
        assert loaded is not None
        assert loaded.description == "Too many people"


def test_review_updates_event_status():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        _setup_temp_db(tmp)

        event_repo = EventRepository()
        review_repo = ReviewRepository()

        event = SafetyEvent(
            camera_id="cam_default",
            event_type="inactivity",
            severity="warning",
            description="Stationary worker",
        )
        event_repo.save_event(event)

        review = EventReview(
            event_id=event.id,
            review_decision="false_positive",
            notes="Worker was resting on break",
        )
        review_repo.save_review(review)

        updated = event_repo.get_event(event.id)
        assert updated.review_status == "false_positive"


def test_camera_seed():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        _setup_temp_db(tmp)
        repo = CameraRepository()
        cam = Camera(id="cam_test", name="Test Cam 2", source_reference="0")
        repo.save_camera(cam)
        cameras = repo.get_cameras()
        assert any(c.id == "cam_test" for c in cameras)


def test_database_integrity_and_backup():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        db = _setup_temp_db(tmp)
        
        # Test integrity check
        health = db.check_integrity()
        assert health["is_healthy"] is True
        assert health["integrity_check"] == "ok"
        assert health["foreign_key_violations"] == 0
        
        # Test backup
        backup_path = tmp / "backup" / "safety_backup.db"
        assert db.backup(backup_path) is True
        assert backup_path.exists()
        assert backup_path.stat().st_size > 0
        
        # Test optimize
        db.optimize()
