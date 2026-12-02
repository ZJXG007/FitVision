import argparse
import json
import time

import cv2

from .camera_manager import open_camera
from .landmark_processor import LandmarkProcessor
from .pose_detector import PoseDetector
from .skeleton_drawer import draw_skeleton

WINDOW = "FitVision Pose - Q or Esc to quit"


def pose_frames(camera_index=0):
    processor = LandmarkProcessor()
    with open_camera(camera_index) as camera, PoseDetector() as detector:
        while True:
            ok, frame = camera.read()
            if not ok or frame is None:
                raise RuntimeError("Camera stopped returning frames.")
            timestamp = time.time_ns() // 1_000_000
            height, width = frame.shape[:2]
            data = processor.process(detector.detect(frame), timestamp, width, height)
            yield frame, data


def main():
    parser = argparse.ArgumentParser(description="FitVision real-time pose preview")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--json", action="store_true", help="Print a pose packet per frame")
    args = parser.parse_args()
    frames = pose_frames(args.camera)
    try:
        for frame, data in frames:
            draw_skeleton(frame, data)
            status = ("Full body" if data["body_complete"]
                      else "Move fully into view" if data["detected"] else "No pose detected")
            cv2.putText(frame, status, (16, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.75,
                        (80, 220, 120), 2)
            cv2.imshow(WINDOW, frame)
            if args.json:
                print(json.dumps(data, allow_nan=False), flush=True)
            if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                break
            if cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break
    except (RuntimeError, cv2.error) as error:
        parser.exit(1, f"FitVision: {error}\n")
    finally:
        frames.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
