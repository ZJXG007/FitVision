"""Run the actual FitVision B analyzer without MediaPipe or a camera.

This demo generates A-format landmark packets for a visible body, runs the
same ExerciseAnalyzer used in production, and draws its live result. It is
useful when validating B independently from A/C before team integration.
"""

from __future__ import annotations

import argparse
import json
import math
import time
from typing import Any

from analysis import EXERCISES, ExerciseAnalyzer

LANDMARKS = (
    "nose",
    "left_shoulder",
    "right_shoulder",
    "left_elbow",
    "right_elbow",
    "left_wrist",
    "right_wrist",
    "left_hip",
    "right_hip",
    "left_knee",
    "right_knee",
    "left_ankle",
    "right_ankle",
)

CONNECTIONS = (
    ("nose", "left_shoulder"),
    ("nose", "right_shoulder"),
    ("left_shoulder", "right_shoulder"),
    ("left_shoulder", "left_elbow"),
    ("left_elbow", "left_wrist"),
    ("right_shoulder", "right_elbow"),
    ("right_elbow", "right_wrist"),
    ("left_shoulder", "left_hip"),
    ("right_shoulder", "right_hip"),
    ("left_hip", "right_hip"),
    ("left_hip", "left_knee"),
    ("left_knee", "left_ankle"),
    ("right_hip", "right_knee"),
    ("right_knee", "right_ankle"),
)

OVERLAY_TIPS = {
    "POSE_NOT_READY": "Move joints into view",
    "SQUAT_DEPTH_SHALLOW": "Squat a little deeper",
    "SQUAT_ASYMMETRY": "Keep both legs balanced",
    "SQUAT_BACK_LEAN": "Chest up, keep back neutral",
    "SQUAT_BACK_LEAN_MILD": "Brace your core",
    "SQUAT_KNEE_VALGUS": "Track knees over toes",
    "PUSHUP_DEPTH_SHALLOW": "Lower your chest more",
    "PUSHUP_BODY_NOT_STRAIGHT": "Brace core, keep body straight",
    "PUSHUP_ARM_ASYMMETRY": "Keep elbows symmetrical",
    "LUNGE_DEPTH_SHALLOW": "Lower into the lunge",
    "LUNGE_TORSO_LEAN": "Keep your torso upright",
    "LUNGE_KNEE_FORWARD": "Keep the front shin vertical",
}

SETTINGS = {
    "squat": {
        "cycle_frames": 120,
        "top": 175.0,
        "good_bottom": 90.0,
        "bad_bottom": 105.0,
    },
    "pushup": {
        "cycle_frames": 110,
        "top": 172.0,
        "good_bottom": 88.0,
        "bad_bottom": 98.0,
    },
    "lunge": {
        "cycle_frames": 125,
        "top": 174.0,
        "good_bottom": 89.0,
        "bad_bottom": 108.0,
    },
}


def pose_shell(timestamp: int) -> dict[str, Any]:
    return {
        "timestamp": timestamp,
        "frame_width": 1000,
        "frame_height": 1000,
        "detected": True,
        "body_complete": True,
        "landmarks": {
            name: {"x": None, "y": None, "z": 0.0, "visibility": 0.0, "valid": False}
            for name in LANDMARKS
        },
    }


def set_point(pose: dict[str, Any], name: str, x: float, y: float) -> None:
    pose["landmarks"][name] = {
        "x": x,
        "y": y,
        "z": 0.0,
        "visibility": 0.99,
        "valid": True,
    }


def set_joint_angle(
    pose: dict[str, Any],
    proximal: str,
    vertex: str,
    distal: str,
    degrees: float,
    vx: float,
    vy: float,
) -> None:
    proximal_direction = math.radians(-90)
    distal_direction = proximal_direction + math.radians(degrees)
    length = 0.1
    set_point(pose, vertex, vx, vy)
    set_point(
        pose,
        proximal,
        vx + length * math.cos(proximal_direction),
        vy + length * math.sin(proximal_direction),
    )
    set_point(
        pose,
        distal,
        vx + length * math.cos(distal_direction),
        vy + length * math.sin(distal_direction),
    )


def make_pose(exercise: str, angle: float, timestamp: int, error: bool) -> dict[str, Any]:
    pose = pose_shell(timestamp)
    if exercise == "pushup":
        set_point(pose, "left_shoulder", 0.34, 0.50)
        set_point(pose, "right_shoulder", 0.36, 0.50)
        set_point(pose, "left_hip", 0.49, 0.50)
        set_point(pose, "right_hip", 0.51, 0.50)
        set_point(pose, "left_ankle", 0.64, 0.50)
        set_point(pose, "right_ankle", 0.66, 0.50)
        if error:
            set_point(pose, "left_hip", 0.49, 0.72)
            set_point(pose, "right_hip", 0.51, 0.72)
        set_point(pose, "nose", 0.30, 0.48)
        set_joint_angle(pose, "left_shoulder", "left_elbow", "left_wrist", angle, 0.40, 0.62)
        set_joint_angle(pose, "right_shoulder", "right_elbow", "right_wrist", angle, 0.46, 0.62)
        return pose

    set_joint_angle(pose, "left_hip", "left_knee", "left_ankle", angle, 0.38, 0.58)
    set_joint_angle(pose, "right_hip", "right_knee", "right_ankle", angle, 0.62, 0.58)
    lean = 38 if error else 4
    shift = math.tan(math.radians(lean)) * 0.18
    set_point(pose, "left_shoulder", 0.46 + shift, 0.30)
    set_point(pose, "right_shoulder", 0.54 + shift, 0.30)
    set_point(pose, "nose", 0.50 + shift, 0.22)
    return pose


def frame_angle(exercise: str, progress: float, error: bool) -> float:
    settings = SETTINGS[exercise]
    if progress < 0.42:
        amount = progress / 0.42
    elif progress < 0.55:
        amount = 1.0
    else:
        amount = 1.0 - (progress - 0.55) / 0.45
    amount = max(0.0, min(1.0, amount))
    amount = amount * amount * (3.0 - 2.0 * amount)
    bottom = settings["bad_bottom"] if error else settings["good_bottom"]
    return settings["top"] + (bottom - settings["top"]) * amount


def draw_pose(frame: Any, pose: dict[str, Any]) -> None:
    import cv2

    height, width = frame.shape[:2]
    points: dict[str, tuple[int, int]] = {}
    for name, item in pose["landmarks"].items():
        if item["valid"]:
            points[name] = (int(item["x"] * width), int(item["y"] * height))
    for first, second in CONNECTIONS:
        if first in points and second in points:
            cv2.line(frame, points[first], points[second], (235, 145, 35), 7, cv2.LINE_AA)
    for point in points.values():
        cv2.circle(frame, point, 5, (245, 245, 245), -1, cv2.LINE_AA)
        cv2.circle(frame, point, 7, (235, 145, 35), 2, cv2.LINE_AA)


def main() -> None:
    parser = argparse.ArgumentParser(description="FitVision B synthetic live demo")
    parser.add_argument("--exercise", choices=sorted(EXERCISES), default="squat")
    parser.add_argument("--cycles", type=int, default=3, help="0 means run until Q/Esc")
    parser.add_argument("--no-window", action="store_true", help="run without opening a window")
    parser.add_argument("--json", action="store_true", help="print analysis every 10 frames")
    parser.add_argument("--training-id", default="synthetic-demo")
    args = parser.parse_args()

    if args.cycles < 0:
        parser.error("--cycles cannot be negative")

    analyzer = ExerciseAnalyzer(args.exercise)
    settings = SETTINGS[args.exercise]
    start_ms = time.time_ns() // 1_000_000
    frame_index = 0
    progress = 0.0
    target_frames = args.cycles * settings["cycle_frames"] if args.cycles else None
    window = "FitVision B synthetic demo - Q or Esc to quit"

    if not args.no_window:
        import cv2
        import numpy as np

        frame = np.full((900, 900, 3), (28, 28, 28), dtype=np.uint8)
    try:
        while target_frames is None or frame_index < target_frames:
            count_before = analyzer.movement.count
            error = count_before % 3 == 0
            angle = frame_angle(args.exercise, progress, error)
            timestamp = start_ms + frame_index * 33
            pose = make_pose(args.exercise, angle, timestamp, error)
            result = analyzer.analyze(pose)
            frame_index += 1
            progress = (progress + 1.0 / settings["cycle_frames"]) % 1.0

            if args.no_window:
                if args.json and frame_index % 10 == 1:
                    print(json.dumps(result, ensure_ascii=False), flush=True)
                continue

            frame[:] = (28, 28, 28)
            draw_pose(frame, pose)
            cv2.putText(
                frame,
                f"{args.exercise.upper()}  {result['phase'].upper()}  COUNT {result['count']}",
                (24, 42),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.85,
                (120, 225, 120),
                2,
                cv2.LINE_AA,
            )
            cv2.putText(
                frame,
                f"SCORE {result['score']}   FRAME {result['frame_id']}",
                (24, 76),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (90, 210, 240),
                2,
                cv2.LINE_AA,
            )
            if result["tips"]:
                code = result["issues"][0] if result["issues"] else ""
                tip = OVERLAY_TIPS.get(code, "Good form")
                cv2.putText(
                    frame,
                    tip,
                    (24, 112),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.65,
                    (80, 170, 250),
                    2,
                    cv2.LINE_AA,
                )
            cv2.putText(
                frame,
                "SYNTHETIC LANDMARKS - NOT CAMERA INPUT",
                (24, 858),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (145, 145, 145),
                1,
                cv2.LINE_AA,
            )
            cv2.imshow(window, frame)
            if args.json:
                print(json.dumps(result, ensure_ascii=False), flush=True)
            if cv2.waitKey(33) & 0xFF in (ord("q"), 27):
                break
            if cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                break
    finally:
        if not args.no_window:
            cv2.destroyAllWindows()

    end_ms = start_ms + max(1, frame_index) * 33
    report = analyzer.build_report(
        args.training_id,
        user_id=1,
        started_at=start_ms,
        ended_at=end_ms,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
