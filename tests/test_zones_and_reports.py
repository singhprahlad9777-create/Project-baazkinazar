"""Unit tests for Custom Hazard Zones and Compliance Reports."""

import tempfile
from pathlib import Path
from datetime import datetime

from safety.zone_manager import ZoneManager
from database.connection import DatabaseConnection
from database.models import SafetyEvent, Camera
from database.repository import EventRepository, CameraRepository
from backend.services.event_service import EventService
import database.connection as conn_mod


def test_custom_hazard_zone_management():
    with tempfile.TemporaryDirectory() as td:
        config_path = Path(td) / "zones.json"
        zm = ZoneManager(config_path=str(config_path))
        
        # Test adding custom zone
        custom_zone = {
            "name": "Robotic Welding Zone",
            "points": [[0.2, 0.2], [0.5, 0.2], [0.5, 0.5], [0.2, 0.5]],
            "severity": "critical",
            "description": "Restricted automated welding perimeter",
        }
        zm.add_zone(custom_zone)
        zm.save_zones()
        assert len(zm.get_zones()) > 0
        assert any(z["name"] == "Robotic Welding Zone" for z in zm.get_zones())
        
        # Test reloading from disk
        zm2 = ZoneManager(config_path=str(config_path))
        assert any(z["name"] == "Robotic Welding Zone" for z in zm2.get_zones())
        
        # Test removing zone
        removed = zm2.remove_zone("Robotic Welding Zone")
        assert removed is True
        assert not any(z["name"] == "Robotic Welding Zone" for z in zm2.get_zones())


def test_compliance_reporting_data_pipeline():
    with tempfile.TemporaryDirectory() as td:
        db_path = Path(td) / "report_test.db"
        db = DatabaseConnection(db_path)
        conn_mod._db = db
        
        CameraRepository().save_camera(Camera(id="cam_default", name="Default Cam", source_reference="0"))
        event_repo = EventRepository()
        
        # Seed test events
        event_repo.save_event(SafetyEvent(
            camera_id="cam_default",
            event_type="ppe_missing",
            severity="critical",
            description="Worker missing hardhat and vest",
        ))
        event_repo.save_event(SafetyEvent(
            camera_id="cam_default",
            event_type="restricted_zone",
            severity="warning",
            description="Zone breach",
        ))
        
        service = EventService()
        events, total = service.list_events(limit=100)
        assert total >= 2
        assert len(events) >= 2
        
        stats = service.get_stats()
        assert stats["total_events"] >= 2
        assert stats["critical"] >= 1
        assert stats["warnings"] >= 1
