"""
Baaz Ki Nazar — Frame Annotator

Draws detection boxes, tracking IDs, safety zones, and status overlays
on video frames.
"""

import cv2
import numpy as np
from typing import Optional
from vision.detector import Detection


# Color scheme (BGR format)
COLORS = {
    "safe": (0, 200, 0),       # Green
    "warning": (0, 180, 255),  # Amber/Orange
    "critical": (0, 0, 255),   # Red
    "person": (255, 180, 0),   # Blue
    "track_id": (255, 255, 255),  # White
    "zone": (0, 0, 200),       # Red zone outline
    "info": (200, 200, 200),   # Gray
    "background": (40, 40, 40),
}

SEVERITY_COLORS = {
    "safe": COLORS["safe"],
    "warning": COLORS["warning"],
    "critical": COLORS["critical"],
}


class FrameAnnotator:
    """Draws overlays on video frames for visualization."""

    def __init__(self, show_confidence: bool = True, show_track_id: bool = True):
        self.show_confidence = show_confidence
        self.show_track_id = show_track_id

    def annotate_frame(
        self,
        frame: np.ndarray,
        detections: list[Detection],
        safety_status: str = "safe",
        active_events: list = None,
        zones: list = None,
        fps: float = 0.0,
        inference_time: float = 0.0,
    ) -> np.ndarray:
        """Draw all annotations on a frame.
        
        Args:
            frame: BGR image
            detections: List of Detection objects
            safety_status: Current safety status (safe/warning/critical)
            active_events: List of active safety events
            zones: List of restricted zone definitions
            fps: Current processing FPS
            inference_time: Last inference time in ms
            
        Returns:
            Annotated frame
        """
        annotated = frame.copy()

        # Draw restricted zones
        if zones:
            self._draw_zones(annotated, zones)

        # Draw detection boxes
        for det in detections:
            self._draw_detection(annotated, det)

        # Draw status bar
        self._draw_status_bar(annotated, safety_status, len(detections), fps, inference_time)

        # Draw active event alerts
        if active_events:
            self._draw_event_alerts(annotated, active_events)

        return annotated

    def _draw_detection(self, frame: np.ndarray, detection: Detection):
        """Draw a single detection box with label."""
        x1, y1, x2, y2 = detection.bbox
        
        # Different colors for different detection types
        if "ppe" in detection.model_source or "ppe" in detection.class_name.lower():
            color = (0, 255, 255)  # Yellow for PPE
        else:
            color = COLORS["person"]  # Blue for persons

        # Draw box
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

        # Build label
        parts = []
        if self.show_track_id and detection.tracker_id is not None:
            parts.append(f"ID:{detection.tracker_id}")
        parts.append(detection.class_name)
        if self.show_confidence:
            parts.append(f"{detection.confidence:.0%}")

        label = " ".join(parts)

        # Draw label background
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        cv2.rectangle(frame, (x1, y1 - th - 8), (x1 + tw + 4, y1), color, -1)
        cv2.putText(
            frame, label, (x1 + 2, y1 - 4),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA,
        )

    def _draw_status_bar(
        self,
        frame: np.ndarray,
        status: str,
        detection_count: int,
        fps: float,
        inference_time: float,
    ):
        """Draw the top status bar."""
        h, w = frame.shape[:2]
        bar_height = 40
        status_color = SEVERITY_COLORS.get(status, COLORS["safe"])

        # Background
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, bar_height), COLORS["background"], -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)

        # Status indicator
        cv2.circle(frame, (20, bar_height // 2), 8, status_color, -1)
        cv2.putText(
            frame, f"STATUS: {status.upper()}", (35, bar_height // 2 + 5),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, status_color, 1, cv2.LINE_AA,
        )

        # Detection count
        cv2.putText(
            frame, f"Persons: {detection_count}", (w // 4, bar_height // 2 + 5),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, COLORS["info"], 1, cv2.LINE_AA,
        )

        # FPS
        cv2.putText(
            frame, f"FPS: {fps:.1f}", (w // 2, bar_height // 2 + 5),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, COLORS["info"], 1, cv2.LINE_AA,
        )

        # Inference time
        cv2.putText(
            frame, f"Infer: {inference_time:.0f}ms", (int(w * 0.7), bar_height // 2 + 5),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, COLORS["info"], 1, cv2.LINE_AA,
        )

        # Baaz Ki Nazar branding
        cv2.putText(
            frame, "BAAZ KI NAZAR", (w - 150, bar_height // 2 + 5),
            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (100, 180, 255), 1, cv2.LINE_AA,
        )

    def _draw_zones(self, frame: np.ndarray, zones: list):
        """Draw restricted zone polygons."""
        h, w = frame.shape[:2]
        for zone in zones:
            points = zone.get("points", [])
            if not points:
                continue

            # Convert relative (0-1) to pixel coordinates
            pts = np.array(
                [[int(p[0] * w), int(p[1] * h)] for p in points],
                dtype=np.int32,
            )

            # Draw zone with transparency
            overlay = frame.copy()
            cv2.fillPoly(overlay, [pts], (0, 0, 100))
            cv2.addWeighted(overlay, 0.3, frame, 0.7, 0, frame)
            cv2.polylines(frame, [pts], True, COLORS["zone"], 2)

            # Zone label
            center_x = int(np.mean([p[0] for p in pts]))
            center_y = int(np.mean([p[1] for p in pts]))
            zone_name = zone.get("name", "Restricted")
            cv2.putText(
                frame, f"RESTRICTED: {zone_name}",
                (center_x - 60, center_y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, COLORS["zone"], 1, cv2.LINE_AA,
            )

    def _draw_event_alerts(self, frame: np.ndarray, events: list):
        """Draw active event alert banners at bottom of frame."""
        h, w = frame.shape[:2]
        y_offset = h - 10

        for event in events[-3:]:  # Show max 3 alerts
            severity = getattr(event, "severity", "warning")
            event_type = getattr(event, "event_type", "unknown")
            description = getattr(event, "description", "")

            color = SEVERITY_COLORS.get(severity, COLORS["warning"])
            text = f"[{severity.upper()}] {event_type}: {description}"

            # Background
            (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
            cv2.rectangle(
                frame, (5, y_offset - th - 8), (tw + 15, y_offset + 4), (0, 0, 0), -1,
            )
            cv2.putText(
                frame, text, (10, y_offset - 2),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1, cv2.LINE_AA,
            )
            y_offset -= th + 14
