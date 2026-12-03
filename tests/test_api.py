"""API smoke tests using FastAPI TestClient."""

import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient

import database.connection as conn_mod
from database.connection import DatabaseConnection
from database.init_db import init_database
from backend.main import app


def _client_with_temp_db():
    td = tempfile.mkdtemp()
    db_path = Path(td) / "api_test.db"
    conn_mod._db = None
    DatabaseConnection(db_path)
    conn_mod._db = DatabaseConnection(db_path)
    init_database(db_path)
    return TestClient(app)


def test_health_endpoint():
    client = _client_with_temp_db()
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["app_name"] == "Baaz Ki Nazar"
    assert data["database"] == "ok"


def test_list_cameras():
    client = _client_with_temp_db()
    resp = client.get("/cameras")
    assert resp.status_code == 200
    cameras = resp.json()
    assert isinstance(cameras, list)
    assert len(cameras) >= 1


def test_list_events_empty():
    client = _client_with_temp_db()
    resp = client.get("/events")
    assert resp.status_code == 200
    data = resp.json()
    assert "events" in data
    assert data["total"] >= 0


def test_stats_endpoint():
    client = _client_with_temp_db()
    resp = client.get("/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert "total_events" in data
    assert "safety_status" in data


def test_rules_endpoint():
    client = _client_with_temp_db()
    resp = client.get("/rules")
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_monitoring_status():
    client = _client_with_temp_db()
    resp = client.get("/monitoring/status")
    assert resp.status_code == 200
    assert resp.json()["is_running"] is False
