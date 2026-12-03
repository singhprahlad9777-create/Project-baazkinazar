"""
Baaz Ki Nazar — Zone Manager

Manages restricted zone definitions for the safety rule engine.
Zones are defined as polygons with normalized (0-1) coordinates.
"""

import json
import logging
from typing import Optional
from pathlib import Path

logger = logging.getLogger(__name__)

DEFAULT_ZONES = [
    {
        "name": "Machine Area",
        "points": [
            [0.0, 0.6],
            [0.3, 0.6],
            [0.3, 1.0],
            [0.0, 1.0],
        ],
        "severity": "critical",
        "description": "Heavy machinery zone - unauthorized entry prohibited",
        "frame_width": 640,
        "frame_height": 480,
    },
    {
        "name": "Storage Zone",
        "points": [
            [0.7, 0.0],
            [1.0, 0.0],
            [1.0, 0.4],
            [0.7, 0.4],
        ],
        "severity": "warning",
        "description": "Storage area - restricted access",
        "frame_width": 640,
        "frame_height": 480,
    },
]


class ZoneManager:
    """Manages restricted zone configurations."""

    def __init__(self, config_path: Optional[str] = None):
        self.zones: list[dict] = []
        self.config_path = config_path

        if config_path and Path(config_path).exists():
            self._load_zones(config_path)
        else:
            self.zones = DEFAULT_ZONES
            logger.info(f"Using {len(self.zones)} default zones")

    def _load_zones(self, path: str):
        """Load zones from a JSON file."""
        try:
            with open(path, "r") as f:
                self.zones = json.load(f)
            logger.info(f"Loaded {len(self.zones)} zones from {path}")
        except Exception as e:
            logger.error(f"Failed to load zones from {path}: {e}")
            self.zones = DEFAULT_ZONES

    def save_zones(self, path: Optional[str] = None):
        """Save zones to a JSON file."""
        save_path = path or self.config_path
        if save_path:
            try:
                with open(save_path, "w") as f:
                    json.dump(self.zones, f, indent=2)
                logger.info(f"Zones saved to {save_path}")
            except Exception as e:
                logger.error(f"Failed to save zones: {e}")

    def get_zones(self) -> list[dict]:
        """Return all configured zones."""
        return self.zones

    def add_zone(self, zone: dict):
        """Add a new restricted zone."""
        required = ["name", "points", "severity"]
        if not all(k in zone for k in required):
            raise ValueError(f"Zone must have: {required}")
        if "frame_width" not in zone:
            zone["frame_width"] = 640
        if "frame_height" not in zone:
            zone["frame_height"] = 480
        self.zones.append(zone)
        logger.info(f"Added zone: {zone['name']}")

    def remove_zone(self, name: str) -> bool:
        """Remove a zone by name."""
        original_count = len(self.zones)
        self.zones = [z for z in self.zones if z["name"] != name]
        removed = len(self.zones) < original_count
        if removed:
            logger.info(f"Removed zone: {name}")
        return removed

    def clear_zones(self):
        """Remove all zones."""
        self.zones = []
