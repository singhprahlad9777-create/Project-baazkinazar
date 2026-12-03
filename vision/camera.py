"""
Baaz Ki Nazar — Camera Module

Handles video capture from webcam, video files, or RTSP streams.
"""

import cv2
import logging
import time
from typing import Optional, Tuple
from pathlib import Path
import numpy as np

logger = logging.getLogger(__name__)


class CameraSource:
    """Manages video capture from various sources."""

    def __init__(
        self,
        source: str = "0",
        frame_width: int = 640,
        frame_height: int = 480,
    ):
        self.source = source
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_open = False
        self._cached_image: Optional[np.ndarray] = None
        self.source_type = self._determine_source_type()
        self.frame_count = 0
        self.fps = 0.0
        self._last_time = time.time()

    def _determine_source_type(self) -> str:
        """Determine if source is webcam, image file, video file, or stream."""
        if str(self.source).isdigit():
            return "webcam"
        elif str(self.source).startswith(("rtsp://", "http://", "https://")):
            return "rtsp"
        elif Path(self.source).exists():
            ext = Path(self.source).suffix.lower()
            if ext in (".jpg", ".jpeg", ".png", ".bmp", ".webp"):
                return "image"
            return "file"
        else:
            return "unknown"

    def open(self) -> bool:
        """Open the video or image source."""
        try:
            if self.source_type == "image":
                self._cached_image = cv2.imread(str(self.source))
                if self._cached_image is None:
                    logger.error(f"Failed to read image source: {self.source}")
                    self.is_open = False
                    return False
                self.is_open = True
                h, w = self._cached_image.shape[:2]
                logger.info(f"Image source loaded: {self.source} ({w}x{h})")
                return True

            if str(self.source).isdigit():
                source_val = int(self.source)
            else:
                source_val = self.source

            self.cap = cv2.VideoCapture(source_val)

            if not self.cap.isOpened():
                logger.error(f"Failed to open camera source: {self.source}")
                # Fallback to test_image.jpg if webcam fails (e.g., on cloud hosting like Render)
                fallback_path = Path(__file__).parent.parent / "test_image.jpg"
                if self.source_type == "webcam" and fallback_path.exists():
                    logger.warning(f"Webcam {self.source} not available. Falling back to test image: {fallback_path}")
                    self.source = str(fallback_path)
                    self.source_type = "image"
                    self._cached_image = cv2.imread(str(self.source))
                    if self._cached_image is not None:
                        self.is_open = True
                        h, w = self._cached_image.shape[:2]
                        logger.info(f"Fallback image source loaded: {self.source} ({w}x{h})")
                        return True

                self.is_open = False
                return False

            # Set resolution for webcam
            if self.source_type == "webcam":
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.frame_width)
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.frame_height)

            self.is_open = True
            actual_w = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            actual_h = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            native_fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
            logger.info(
                f"Camera opened: {self.source} ({self.source_type}) "
                f"Resolution: {actual_w}x{actual_h}, FPS: {native_fps:.1f}"
            )
            return True

        except Exception as e:
            logger.error(f"Error opening camera: {e}")
            self.is_open = False
            return False

    def read_frame(self) -> Tuple[bool, Optional["cv2.Mat"]]:
        """Read a single frame from the video source."""
        if not self.is_open:
            return False, None

        if self.source_type == "image":
            if self._cached_image is None:
                return False, None
            self.frame_count += 1
            current_time = time.time()
            elapsed = current_time - self._last_time
            if elapsed > 0:
                self.fps = 1.0 / elapsed
            self._last_time = current_time
            return True, self._cached_image.copy()

        if self.cap is None:
            return False, None

        ret, frame = self.cap.read()

        if not ret:
            if self.source_type == "file":
                logger.info("End of video file reached")
                # Loop video files
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, frame = self.cap.read()
                if not ret:
                    return False, None
            else:
                logger.warning("Failed to read frame from camera")
                return False, None

        self.frame_count += 1

        # Calculate FPS
        current_time = time.time()
        elapsed = current_time - self._last_time
        if elapsed > 0:
            self.fps = 1.0 / elapsed
        self._last_time = current_time

        return True, frame

    def get_info(self) -> dict:
        """Return camera status information."""
        info = {
            "source": self.source,
            "source_type": self.source_type,
            "is_open": self.is_open,
            "frame_count": self.frame_count,
            "fps": round(self.fps, 1),
        }
        if self.cap and self.is_open:
            info["width"] = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            info["height"] = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            info["native_fps"] = round(self.cap.get(cv2.CAP_PROP_FPS), 1)
            if self.source_type == "file":
                total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
                info["total_frames"] = total_frames
                info["current_frame"] = int(
                    self.cap.get(cv2.CAP_PROP_POS_FRAMES)
                )
        return info

    def release(self):
        """Release the video source."""
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self._cached_image = None
        self.is_open = False
        logger.info("Camera released")

    def __del__(self):
        self.release()
