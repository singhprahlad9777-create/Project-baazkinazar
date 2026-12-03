"""Pydantic schemas for cameras and monitoring."""

from typing import Optional
from pydantic import BaseModel


class CameraResponse(BaseModel):
    id: str
    name: str
    source_type: str
    source_reference: str
    enabled: bool
    created_at: str


class MonitoringStartRequest(BaseModel):
    camera_source: Optional[str] = None
    model_path: Optional[str] = None


class MonitoringStatusResponse(BaseModel):
    is_running: bool
    is_initialized: bool
    safety_status: str
    frame_count: int
    fps: float
    inference_time_ms: float
    detection_count: int
    camera: Optional[dict] = None
    detector: Optional[dict] = None
    tracker: Optional[dict] = None


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    database: str
    model_loaded: bool
    monitoring_active: bool
