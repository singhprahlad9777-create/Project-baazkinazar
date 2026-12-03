"""
Quick Phase-2 demo: run YOLOv8 person detection on bus.jpg and save annotated output.

Usage:
  python scripts/demo_detect.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(ROOT))

import cv2

from vision.detector import ObjectDetector
from vision.annotator import FrameAnnotator


def main():
    image_path = ROOT / "bus.jpg"
    if not image_path.exists():
        print(f"Image not found: {image_path}")
        return 1

    frame = cv2.imread(str(image_path))
    detector = ObjectDetector(
        model_path=str(ROOT / "yolov8n.pt"),
        confidence=0.5,
        device="mps",
    )
    if not detector.model_loaded:
        detector = ObjectDetector(
            model_path=str(ROOT / "yolov8n.pt"),
            confidence=0.5,
            device="cpu",
        )

    detections = detector.detect_persons(frame)
    print(f"Detected {len(detections)} person(s)")
    for d in detections:
        print(f"  - {d.class_name} conf={d.confidence:.2f} bbox={d.bbox}")

    annotator = FrameAnnotator()
    annotated = annotator.annotate_frame(
        frame,
        detections,
        safety_status="safe",
        fps=0,
        inference_time=detector.inference_time * 1000,
    )

    out = ROOT / "evidence" / "demo_detect_bus.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out), annotated)
    print(f"Saved: {out}")
    print(f"Inference: {detector.inference_time * 1000:.0f}ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
