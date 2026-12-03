"""
Baaz Ki Nazar — Monitoring Service

Singleton that wires VideoProcessor + SafetyRuleEngine + EventManager.
"""

import logging
from typing import Optional

from config.settings import get_settings
from vision.video_processor import VideoProcessor
from safety.rule_engine import SafetyRuleEngine
from safety.event_manager import EventManager
from safety.zone_manager import ZoneManager

logger = logging.getLogger(__name__)


class MonitoringService:
    """Orchestrates the full safety monitoring pipeline."""

    def __init__(self):
        self.settings = get_settings()
        self.processor = VideoProcessor()
        self.rule_engine = SafetyRuleEngine()
        self.event_manager = EventManager(camera_id="cam_default")
        
        zones_file = str(self.settings.project_root / "data" / "zones.json")
        self.zone_manager = ZoneManager(config_path=zones_file)
        self.processor.set_zones(self.zone_manager.get_zones())
        self._initialized = False

    def sync_zones(self):
        """Sync zones from zone manager to processor and persist."""
        zones = self.zone_manager.get_zones()
        self.processor.set_zones(zones)
        self.zone_manager.save_zones()

    def initialize(
        self,
        camera_source: Optional[str] = None,
        model_path: Optional[str] = None,
    ) -> bool:
        """Initialize the video processor and wire the safety callback."""
        ok = self.processor.initialize(
            camera_source=camera_source,
            model_path=model_path,
        )
        if not ok:
            return False

        self.event_manager.set_evidence_callback(
            self.processor.save_evidence_frame
        )
        self.processor.set_zones(self.zone_manager.get_zones())
        self.processor.set_safety_callback(self._safety_callback)
        self._initialized = True
        logger.info("Monitoring service initialized")
        return True

    def _safety_callback(self, detections, tracker, ppe_detections, frame, camera_id):
        """Called by VideoProcessor each processed frame."""
        zones = self.zone_manager.get_zones()
        status, evaluations = self.rule_engine.evaluate(
            detections, tracker, zones=zones, ppe_detections=ppe_detections
        )
        if evaluations:
            self.event_manager.process_evaluations(evaluations, frame=frame)
        return status, self.event_manager.get_active_events()

    def start(
        self,
        camera_source: Optional[str] = None,
        model_path: Optional[str] = None,
    ) -> bool:
        """Start monitoring."""
        if not self._initialized:
            if not self.initialize(camera_source, model_path):
                return False
        elif camera_source or model_path:
            self.processor.stop()
            if not self.initialize(camera_source, model_path):
                return False

        return self.processor.start()

    def stop(self):
        """Stop monitoring."""
        self.processor.stop()

    @property
    def is_running(self) -> bool:
        return self.processor.is_running

    def get_status(self) -> dict:
        return self.processor.get_status()

    def get_latest_frame(self):
        return self.processor.get_latest_frame()


_service: Optional[MonitoringService] = None


def get_monitoring_service() -> MonitoringService:
    """Get or create the monitoring service singleton."""
    global _service
    if _service is None:
        _service = MonitoringService()
    return _service
