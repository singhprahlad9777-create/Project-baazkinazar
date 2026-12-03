"""
Baaz Ki Nazar — Video Processor

Orchestrates the full vision pipeline: capture → detect → track → annotate.
Runs as a processing loop and exposes results for the dashboard and API.
"""

import cv2
import time
import logging
import threading
from typing import Optional, Callable
from pathlib import Path

import numpy as np

from config.settings import get_settings
from vision.camera import CameraSource
from vision.detector import ObjectDetector, Detection
from vision.tracker import ObjectTracker
from vision.annotator import FrameAnnotator

logger = logging.getLogger(__name__)


class VideoProcessor:
    """Main video processing pipeline."""

    def __init__(self):
        self.settings = get_settings()
        self.camera: Optional[CameraSource] = None
        self.detector: Optional[ObjectDetector] = None
        self.ppe_detector: Optional[ObjectDetector] = None
        self.tracker: Optional[ObjectTracker] = None
        self.annotator = FrameAnnotator()

        # Processing state
        self.is_running = False
        self.is_initialized = False
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

        # Latest results (thread-safe via lock)
        self._lock = threading.Lock()
        self._latest_frame: Optional[np.ndarray] = None
        self._latest_annotated: Optional[np.ndarray] = None
        self._latest_detections: list[Detection] = []
        self._safety_status: str = "safe"
        self._fps: float = 0.0
        self._frame_count: int = 0
        self._inference_time: float = 0.0

        # Callback for safety evaluation
        self._safety_callback: Optional[Callable] = None
        self.zones: list[dict] = []

    def set_zones(self, zones: list[dict]):
        """Set dynamic restricted hazard zones."""
        self.zones = zones

    def initialize(
        self,
        camera_source: Optional[str] = None,
        model_path: Optional[str] = None,
    ) -> bool:
        """Initialize all pipeline components."""
        settings = self.settings

        # Initialize person detector
        model = model_path or settings.yolo_model_path
        try:
            self.detector = ObjectDetector(
                model_path=model,
                confidence=settings.yolo_confidence,
                iou_threshold=settings.yolo_iou_threshold,
                device=settings.yolo_device,
                img_size=settings.yolo_img_size,
            )
        except Exception as e:
            logger.error(f"Failed to initialize detector: {e}")
            # Fallback to CPU
            try:
                self.detector = ObjectDetector(
                    model_path=model,
                    confidence=settings.yolo_confidence,
                    iou_threshold=settings.yolo_iou_threshold,
                    device="cpu",
                    img_size=settings.yolo_img_size,
                )
            except Exception as e2:
                logger.error(f"Failed to initialize detector on CPU: {e2}")
                return False
        
        # Initialize PPE detector if model exists
        ppe_model_path = Path(__file__).parent.parent / "models" / "ppe_best.pt"
        if ppe_model_path.exists():
            try:
                self.ppe_detector = ObjectDetector(
                    model_path=str(ppe_model_path),
                    confidence=settings.yolo_confidence,
                    iou_threshold=settings.yolo_iou_threshold,
                    device=settings.yolo_device,
                    img_size=settings.yolo_img_size,
                )
                logger.info(f"PPE detector loaded from {ppe_model_path}")
            except Exception as e:
                logger.warning(f"Failed to load PPE detector on {settings.yolo_device}: {e}, trying CPU")
                try:
                    self.ppe_detector = ObjectDetector(
                        model_path=str(ppe_model_path),
                        confidence=settings.yolo_confidence,
                        iou_threshold=settings.yolo_iou_threshold,
                        device="cpu",
                        img_size=settings.yolo_img_size,
                    )
                    logger.info(f"PPE detector loaded on CPU from {ppe_model_path}")
                except Exception as e2:
                    logger.warning(f"Failed to load PPE detector on CPU: {e2}")
        else:
            logger.warning(f"PPE model not found at {ppe_model_path}")

        # Initialize tracker
        self.tracker = ObjectTracker(
            track_thresh=settings.track_thresh,
            track_buffer=settings.track_buffer,
            match_thresh=settings.match_thresh,
        )

        # Initialize camera
        source = camera_source or settings.camera_source
        self.camera = CameraSource(
            source=source,
            frame_width=settings.frame_width,
            frame_height=settings.frame_height,
        )

        self.is_initialized = True
        logger.info("Video processor initialized")
        return True

    def set_safety_callback(self, callback: Callable):
        """Set the callback function for safety evaluation.
        
        The callback receives (detections, tracker, frame, camera_id)
        and should return (safety_status, active_events).
        """
        self._safety_callback = callback

    def start(self) -> bool:
        """Start the processing loop in a background thread."""
        if not self.is_initialized:
            logger.error("Processor not initialized. Call initialize() first.")
            return False

        if self.is_running:
            logger.warning("Processor already running")
            return True

        if self.camera is None or not self.camera.open():
            logger.error("Failed to open camera")
            return False

        self._stop_event.clear()
        self.is_running = True

        self._thread = threading.Thread(target=self._process_loop, daemon=True)
        self._thread.start()
        logger.info("Video processing started")
        return True

    def stop(self):
        """Stop the processing loop."""
        self._stop_event.set()
        self.is_running = False

        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5.0)

        if self.camera:
            self.camera.release()

        if self.tracker:
            self.tracker.reset()

        logger.info("Video processing stopped")

    def _process_loop(self):
        """Main processing loop running in background thread."""
        frame_skip = self.settings.frame_skip
        frame_idx = 0
        active_events = []

        while not self._stop_event.is_set():
            if self.camera is None:
                break

            ret, frame = self.camera.read_frame()
            if not ret or frame is None:
                time.sleep(0.1)
                continue

            frame_idx += 1

            # Frame skip for performance
            if frame_idx % frame_skip != 0:
                continue

            try:
                # Resize frame
                frame = cv2.resize(
                    frame,
                    (self.settings.frame_width, self.settings.frame_height),
                )

                # Detect persons
                person_detections = self.detector.detect_persons(frame) if self.detector else []
                
                # Detect PPE equipment if model exists
                ppe_detections = []
                if self.ppe_detector:
                    try:
                        ppe_detections = self.ppe_detector.detect(frame)
                    except Exception as e:
                        logger.error(f"PPE detection error: {e}")
                
                # Combine detections for tracking (track persons only)
                detections = person_detections

                # Track persons
                if self.tracker and detections:
                    detections = self.tracker.update(detections)
                elif self.tracker:
                    self.tracker.update([])

                # Safety evaluation
                safety_status = "safe"
                if self._safety_callback and self.tracker:
                    try:
                        safety_status, active_events = self._safety_callback(
                            detections, self.tracker, ppe_detections, frame, "cam_default"
                        )
                    except Exception as e:
                        logger.error(f"Safety callback error: {e}")

                # Annotate
                annotated = self.annotator.annotate_frame(
                    frame,
                    detections + ppe_detections, # Combine for annotation
                    safety_status=safety_status,
                    active_events=active_events,
                    zones=self.zones or self.settings.restricted_zones,
                    fps=self.camera.fps if self.camera else 0,
                    inference_time=(self.detector.inference_time * 1000) if self.detector else 0,
                )

                # Update shared state
                with self._lock:
                    self._latest_frame = frame
                    self._latest_annotated = annotated
                    self._latest_detections = detections
                    self._safety_status = safety_status
                    self._fps = self.camera.fps if self.camera else 0
                    self._frame_count = frame_idx
                    self._inference_time = (
                        self.detector.inference_time * 1000 if self.detector else 0
                    )

            except Exception as e:
                logger.error(f"Processing error: {e}")
                time.sleep(0.1)

            # Small sleep to prevent CPU hogging
            time.sleep(0.01)

        self.is_running = False

    def get_latest_frame(self) -> Optional[np.ndarray]:
        """Get the latest annotated frame (thread-safe)."""
        with self._lock:
            return self._latest_annotated.copy() if self._latest_annotated is not None else None

    def get_latest_raw_frame(self) -> Optional[np.ndarray]:
        """Get the latest raw frame (thread-safe)."""
        with self._lock:
            return self._latest_frame.copy() if self._latest_frame is not None else None

    def get_latest_detections(self) -> list[Detection]:
        """Get the latest detections (thread-safe)."""
        with self._lock:
            return list(self._latest_detections)

    def get_safety_status(self) -> str:
        """Get current safety status."""
        with self._lock:
            return self._safety_status

    def get_status(self) -> dict:
        """Get comprehensive processor status."""
        with self._lock:
            return {
                "is_running": self.is_running,
                "is_initialized": self.is_initialized,
                "frame_count": self._frame_count,
                "fps": round(self._fps, 1),
                "inference_time_ms": round(self._inference_time, 1),
                "safety_status": self._safety_status,
                "detection_count": len(self._latest_detections),
                "camera": self.camera.get_info() if self.camera else None,
                "detector": self.detector.get_status() if self.detector else None,
                "tracker": self.tracker.get_status() if self.tracker else None,
            }

    def save_evidence_frame(
        self, frame: Optional[np.ndarray] = None, event_id: str = ""
    ) -> str:
        """Save a frame as evidence. Returns the saved file path."""
        if frame is None:
            frame = self.get_latest_raw_frame()
        if frame is None:
            return ""

        evidence_dir = self.settings.evidence_dir
        evidence_dir.mkdir(parents=True, exist_ok=True)
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = f"evidence_{event_id}_{timestamp}.jpg"
        filepath = str(evidence_dir / filename)

        try:
            cv2.imwrite(filepath, frame)
            logger.info(f"Evidence frame saved: {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Failed to save evidence frame: {e}")
            return ""
