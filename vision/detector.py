"""
Baaz Ki Nazar — YOLOv8 Object Detector

Wraps ultralytics YOLOv8 for person detection and optional
PPE / fire-smoke detection using separate models.
"""

import logging
import time
from typing import Optional
from dataclasses import dataclass, field

import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class Detection:
    """A single detected object."""
    class_id: int = 0
    class_name: str = ""
    confidence: float = 0.0
    bbox: list = field(default_factory=lambda: [0, 0, 0, 0])  # x1, y1, x2, y2
    tracker_id: Optional[int] = None
    model_source: str = "yolov8n"  # Which model produced this detection


class ObjectDetector:
    """YOLOv8-based object detector with support for multiple models."""

    def __init__(
        self,
        model_path: str = "yolov8n.pt",
        confidence: float = 0.5,
        iou_threshold: float = 0.45,
        device: str = "mps",
        img_size: int = 640,
    ):
        self.model_path = model_path
        self.confidence = confidence
        self.iou_threshold = iou_threshold
        self.device = device
        self.img_size = img_size
        self.model = None
        self.model_loaded = False
        self.class_names: dict = {}
        self.inference_time: float = 0.0
        self._load_model()

    def _load_model(self):
        """Load the YOLOv8 model."""
        try:
            from ultralytics import YOLO

            logger.info(f"Loading YOLOv8 model: {self.model_path}")
            self.model = YOLO(self.model_path)

            # Get class names
            if hasattr(self.model, 'names'):
                self.class_names = self.model.names
            
            self.model_loaded = True
            logger.info(
                f"Model loaded successfully. "
                f"Classes: {list(self.class_names.values()) if self.class_names else 'unknown'}"
            )
        except Exception as e:
            logger.error(f"Failed to load model {self.model_path}: {e}")
            self.model_loaded = False

    def detect(self, frame: np.ndarray) -> list[Detection]:
        """Run detection on a single frame."""
        if not self.model_loaded or self.model is None:
            return []

        start_time = time.time()

        try:
            # Lower confidence for helmet/gloves to improve detection sensitivity
            # Default threshold is self.confidence
            results = self.model(
                frame,
                conf=0.1,  # Lowered global threshold for more recall
                iou=self.iou_threshold,
                device=self.device,
                imgsz=self.img_size,
                verbose=False,
            )

            self.inference_time = time.time() - start_time

            detections = []
            for result in results:
                if result.boxes is None:
                    continue

                boxes = result.boxes
                for i in range(len(boxes)):
                    box = boxes[i]
                    class_id = int(box.cls[0])
                    confidence = float(box.conf[0])
                    
                    # Custom thresholding
                    class_name = self.class_names.get(class_id, f"class_{class_id}")
                    if "helmet" in class_name or "goggles" in class_name:
                        if confidence < 0.15: 
                            continue
                    elif "gloves" in class_name:
                        if confidence < 0.05: # Very low threshold for difficult gloves
                            continue
                    elif confidence < self.confidence:
                        continue
                        
                    bbox = box.xyxy[0].cpu().numpy().tolist()

                    detections.append(Detection(
                        class_id=class_id,
                        class_name=class_name,
                        confidence=confidence,
                        bbox=[int(b) for b in bbox],
                        model_source=self.model_path,
                    ))

            return detections


        except Exception as e:
            logger.error(f"Detection failed: {e}")
            self.inference_time = time.time() - start_time
            return []

    def detect_persons(self, frame: np.ndarray) -> list[Detection]:
        """Detect only persons in the frame (COCO class 0)."""
        all_detections = self.detect(frame)
        return [d for d in all_detections if d.class_name == "person"]
    
    def detect_ppe(self, frame: np.ndarray, ppe_model_path: str = None) -> list[Detection]:
        """Detect PPE equipment using the trained PPE model."""
        if ppe_model_path is None:
            ppe_model_path = str(Path(__file__).parent.parent / "models" / "ppe_best.pt")
        """Detect PPE equipment using the trained PPE model."""
        try:
            from ultralytics import YOLO
            # Load PPE model (could be cached)
            ppe_model = YOLO(ppe_model_path)
            
            results = ppe_model(
                frame,
                conf=self.confidence,
                iou=self.iou_threshold,
                device=self.device,
                imgsz=self.img_size,
                verbose=False,
            )
            
            ppe_detections = []
            for result in results:
                if result.boxes is None:
                    continue
                
                boxes = result.boxes
                for i in range(len(boxes)):
                    box = boxes[i]
                    class_id = int(box.cls[0])
                    confidence = float(box.conf[0])
                    bbox = box.xyxy[0].cpu().numpy().tolist()
                    
                    # Get PPE class names from model
                    ppe_class_names = ppe_model.names
                    class_name = ppe_class_names.get(class_id, f"ppe_class_{class_id}")
                    
                    ppe_detections.append(Detection(
                        class_id=class_id,
                        class_name=class_name,
                        confidence=confidence,
                        bbox=[int(b) for b in bbox],
                        model_source=ppe_model_path,
                    ))
            
            return ppe_detections
        except Exception as e:
            logger.error(f"PPE detection failed: {e}")
            return []

    def get_status(self) -> dict:
        """Return detector status information."""
        return {
            "model_path": self.model_path,
            "model_loaded": self.model_loaded,
            "device": self.device,
            "confidence_threshold": self.confidence,
            "iou_threshold": self.iou_threshold,
            "class_count": len(self.class_names),
            "class_names": list(self.class_names.values()),
            "last_inference_time_ms": round(self.inference_time * 1000, 1),
        }
