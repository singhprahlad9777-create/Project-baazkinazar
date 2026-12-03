"""
Baaz Ki Nazar — Native Desktop Real-Time Runner

Runs live computer vision, PPE detection, tracking, and hazard zones
in a native high-FPS OpenCV desktop window (press 'q' to quit).

Usage:
  python scripts/run_live.py
  python scripts/run_live.py --source 0
  python scripts/run_live.py --source /path/to/video.mp4
"""

import sys
import argparse
from pathlib import Path

ROOT = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(ROOT))

import cv2
from database.init_db import init_database
from backend.services.monitoring_service import get_monitoring_service


def main():
    parser = argparse.ArgumentParser(description="Baaz Ki Nazar Native Vision Runner")
    parser.add_argument("--source", type=str, default="0", help="Camera index (0) or video file path")
    args = parser.parse_args()

    init_database()
    monitoring = get_monitoring_service()
    
    print("=" * 60)
    print("🦅 BAAZ KI NAZAR — NATIVE DESKTOP VISION MONITOR")
    print("=" * 60)
    print(f"Connecting to video source: {args.source}")
    print("Controls: Press 'q' in the video window to exit.")
    print("=" * 60)

    if not monitoring.start(camera_source=args.source):
        print("❌ Error: Could not initialize camera/video stream.")
        return 1

    window_name = "Baaz Ki Nazar — Factory Safety Monitor"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(window_name, 960, 720)

    try:
        while True:
            frame = monitoring.get_latest_frame()
            if frame is not None:
                cv2.imshow(window_name, frame)
            
            key = cv2.waitKey(15) & 0xFF
            if key == ord('q') or key == 27:  # 'q' or ESC
                break
    except KeyboardInterrupt:
        pass
    finally:
        monitoring.stop()
        cv2.destroyAllWindows()
        print("\nMonitoring stopped cleanly.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
