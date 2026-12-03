"""
Baaz Ki Nazar — Application Configuration

Central configuration module. All configurable parameters are defined here
with sensible defaults. Override via environment variables or .env file.
"""

import os
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings
from pydantic import Field


# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent.resolve()


class AppSettings(BaseSettings):
    """Application-wide settings."""

    # --- Application ---
    app_name: str = "Baaz Ki Nazar"
    app_version: str = "1.0.0"
    debug: bool = False

    # --- Paths ---
    project_root: Path = PROJECT_ROOT
    data_dir: Path = PROJECT_ROOT / "data"
    evidence_dir: Path = PROJECT_ROOT / "evidence"
    models_dir: Path = PROJECT_ROOT / "models"
    database_path: Path = PROJECT_ROOT / "data" / "baaz_ki_nazar.db"

    # --- Video Capture ---
    camera_source: str = "0"  # "0" for webcam, or file path, or RTSP URL
    frame_width: int = 640
    frame_height: int = 480
    frame_skip: int = 2  # Process every Nth frame (1 = every frame)
    max_fps: int = 30

    # --- YOLOv8 Detection ---
    yolo_model_path: str = str(PROJECT_ROOT / "yolov8n.pt")
    yolo_confidence: float = 0.5
    yolo_iou_threshold: float = 0.45
    yolo_device: str = "mps"  # "mps" for Apple Silicon, "cpu", or "cuda"
    yolo_img_size: int = 640

    # --- PPE Detection Model ---
    ppe_model_path: Optional[str] = str(PROJECT_ROOT / "models" / "ppe_best.pt")
    ppe_confidence: float = 0.45

    # --- Fire/Smoke Detection Model ---
    fire_model_path: Optional[str] = None  # Path to trained fire model
    fire_confidence: float = 0.50

    # --- Object Tracking ---
    tracker_type: str = "bytetrack"
    track_thresh: float = 0.25
    track_buffer: int = 30  # Frames to keep lost tracks
    match_thresh: float = 0.8

    # --- Safety Rules ---
    min_detection_duration: float = 2.0  # Seconds before triggering alert
    event_cooldown: float = 30.0  # Seconds between duplicate events
    confidence_threshold_warning: float = 0.5
    confidence_threshold_critical: float = 0.7
    inactivity_threshold: float = 60.0  # Seconds of no movement

    # --- Restricted Zones ---
    # Defined as list of polygon coordinates (relative 0-1)
    # Format: [{"name": "Zone A", "points": [[x1,y1],[x2,y2],...], "severity": "critical"}]
    restricted_zones: list = Field(default_factory=list)

    # --- FastAPI ---
    api_host: str = "127.0.0.1"
    api_port: int = 8000

    # --- Streamlit ---
    streamlit_port: int = 8501

    # --- Event Storage ---
    max_events_display: int = 100
    evidence_retention_days: int = 30

    model_config = {
        "env_file": str(PROJECT_ROOT / ".env"),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


# Singleton settings instance
_settings: Optional[AppSettings] = None


def get_settings() -> AppSettings:
    """Get or create the application settings singleton."""
    global _settings
    if _settings is None:
        _settings = AppSettings()
        # Ensure directories exist
        _settings.evidence_dir.mkdir(parents=True, exist_ok=True)
        _settings.database_path.parent.mkdir(parents=True, exist_ok=True)
    return _settings
