"""
Train PPE Detection model using YOLOv8n on Apple Silicon (MPS).
"""

import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(ROOT))

from ultralytics import YOLO


def main():
    data_yaml = ROOT / "PPE detection.v1i.yolov8" / "data.yaml"
    model = YOLO(str(ROOT / "yolov8n.pt"))

    print(f"Starting PPE training with data: {data_yaml}")
    print("Device: mps (Apple Silicon GPU)")

    results = model.train(
        data=str(data_yaml),
        epochs=15,  # Fast 15 epochs for demo
        imgsz=640,
        batch=16,
        device="mps",
        project=str(ROOT / "runs" / "detect"),
        name="ppe_yolov8n",
        save=True,
        workers=4,
    )

    # Copy best weights to models/ppe_best.pt
    best_weights = ROOT / "runs" / "detect" / "ppe_yolov8n" / "weights" / "best.pt"
    target_weights = ROOT / "models" / "ppe_best.pt"

    if best_weights.exists():
        import shutil
        target_weights.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(best_weights, target_weights)
        print(f"PPE model saved to: {target_weights}")
    else:
        print(f"Warning: {best_weights} not found")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
