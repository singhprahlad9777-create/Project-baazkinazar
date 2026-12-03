"""
Baaz Ki Nazar — Object Tracker

Multi-object tracking using the supervision library's ByteTrack implementation.
Maintains track IDs across frames and records track history.
"""

import logging
import time
from typing import Optional
from dataclasses import dataclass, field

import numpy as np
import supervision as sv

from vision.detector import Detection

logger = logging.getLogger(__name__)


@dataclass
class TrackedObject:
    """A tracked object with temporal information."""
    track_id: int = 0
    class_name: str = ""
    confidence: float = 0.0
    bbox: list = field(default_factory=lambda: [0, 0, 0, 0])
    first_seen: float = 0.0
    last_seen: float = 0.0
    duration: float = 0.0
    positions: list = field(default_factory=list)  # Recent center positions
    is_moving: bool = True
    last_movement_time: float = 0.0


class ObjectTracker:
    """ByteTrack-based multi-object tracker via supervision."""

    def __init__(
        self,
        track_thresh: float = 0.25,
        track_buffer: int = 30,
        match_thresh: float = 0.8,
        movement_threshold: float = 15.0,  # Pixels to consider "movement"
        max_position_history: int = 30,
    ):
        self.track_thresh = track_thresh
        self.track_buffer = track_buffer
        self.match_thresh = match_thresh
        self.movement_threshold = movement_threshold
        self.max_position_history = max_position_history

        # Initialize ByteTrack
        self.tracker = sv.ByteTrack(
            track_activation_threshold=track_thresh,
            lost_track_buffer=track_buffer,
            minimum_matching_threshold=match_thresh,
            frame_rate=30,
        )

        # Track history: {track_id: TrackedObject}
        self.tracks: dict[int, TrackedObject] = {}
        self._active_track_ids: set[int] = set()

    def update(self, detections: list[Detection]) -> list[Detection]:
        """Update tracker with new detections and return tracked detections.
        
        Args:
            detections: List of Detection objects from the detector
            
        Returns:
            List of Detection objects with tracker_id assigned
        """
        if not detections:
            self._active_track_ids.clear()
            return []

        current_time = time.time()

        # Convert detections to supervision format
        xyxy = np.array([d.bbox for d in detections], dtype=np.float32)
        confidence = np.array([d.confidence for d in detections], dtype=np.float32)
        class_id = np.array([d.class_id for d in detections], dtype=int)

        sv_detections = sv.Detections(
            xyxy=xyxy,
            confidence=confidence,
            class_id=class_id,
        )

        # Run ByteTrack
        tracked = self.tracker.update_with_detections(sv_detections)

        # Map back to Detection objects
        tracked_detections = []
        new_active_ids = set()

        if tracked.tracker_id is not None:
            for i in range(len(tracked.tracker_id)):
                track_id = int(tracked.tracker_id[i])
                new_active_ids.add(track_id)

                # Find matching original detection
                bbox = tracked.xyxy[i].tolist()
                conf = float(tracked.confidence[i]) if tracked.confidence is not None else 0.0
                cls_id = int(tracked.class_id[i]) if tracked.class_id is not None else 0

                # Find original class name
                class_name = "person"
                for d in detections:
                    if cls_id == d.class_id:
                        class_name = d.class_name
                        break

                det = Detection(
                    class_id=cls_id,
                    class_name=class_name,
                    confidence=conf,
                    bbox=[int(b) for b in bbox],
                    tracker_id=track_id,
                )
                tracked_detections.append(det)

                # Update track history
                center_x = (bbox[0] + bbox[2]) / 2
                center_y = (bbox[1] + bbox[3]) / 2

                if track_id in self.tracks:
                    track = self.tracks[track_id]
                    track.confidence = conf
                    track.bbox = [int(b) for b in bbox]
                    track.last_seen = current_time
                    track.duration = current_time - track.first_seen

                    # Check movement
                    if track.positions:
                        last_pos = track.positions[-1]
                        dist = ((center_x - last_pos[0])**2 +
                                (center_y - last_pos[1])**2) ** 0.5
                        if dist > self.movement_threshold:
                            track.is_moving = True
                            track.last_movement_time = current_time
                        else:
                            # Only mark as not moving after sustained stillness
                            track.is_moving = (
                                current_time - track.last_movement_time < 5.0
                            )

                    track.positions.append((center_x, center_y))
                    if len(track.positions) > self.max_position_history:
                        track.positions.pop(0)
                else:
                    self.tracks[track_id] = TrackedObject(
                        track_id=track_id,
                        class_name=class_name,
                        confidence=conf,
                        bbox=[int(b) for b in bbox],
                        first_seen=current_time,
                        last_seen=current_time,
                        last_movement_time=current_time,
                        positions=[(center_x, center_y)],
                    )

        self._active_track_ids = new_active_ids

        # Clean old tracks (not seen for > track_buffer seconds)
        stale_ids = [
            tid for tid, t in self.tracks.items()
            if current_time - t.last_seen > self.track_buffer
        ]
        for tid in stale_ids:
            del self.tracks[tid]

        return tracked_detections

    def get_active_tracks(self) -> list[TrackedObject]:
        """Get currently active tracked objects."""
        return [
            self.tracks[tid]
            for tid in self._active_track_ids
            if tid in self.tracks
        ]

    def get_track(self, track_id: int) -> Optional[TrackedObject]:
        """Get a specific tracked object."""
        return self.tracks.get(track_id)

    def get_inactive_tracks(self, min_inactive_seconds: float = 60.0) -> list[TrackedObject]:
        """Get tracks that have been stationary for too long."""
        current_time = time.time()
        return [
            track for track in self.get_active_tracks()
            if not track.is_moving
            and (current_time - track.last_movement_time) >= min_inactive_seconds
        ]

    def reset(self):
        """Reset the tracker state."""
        self.tracker = sv.ByteTrack(
            track_activation_threshold=self.track_thresh,
            lost_track_buffer=self.track_buffer,
            minimum_matching_threshold=self.match_thresh,
            frame_rate=30,
        )
        self.tracks.clear()
        self._active_track_ids.clear()

    def get_status(self) -> dict:
        """Return tracker status."""
        return {
            "active_tracks": len(self._active_track_ids),
            "total_tracks": len(self.tracks),
            "track_ids": sorted(self._active_track_ids),
        }
