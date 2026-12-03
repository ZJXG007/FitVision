"""Synthetic pose builders used by the algorithm tests."""

from __future__ import annotations

import math
from typing import Any

LANDMARK_NAMES = (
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


def pose_shell() -> dict[str, Any]:
    return {
        "timestamp": 1_000,
        "frame_width": 1000,
        "frame_height": 1000,
        "detected": True,
        "body_complete": True,
        "landmarks": {
            name: {"x": None, "y": None, "z": 0.0, "visibility": 0.0, "valid": False}
            for name in LANDMARK_NAMES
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
    length: float = 0.1,
) -> None:
    proximal_direction = math.radians(-90)
    distal_direction = proximal_direction + math.radians(degrees)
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


def make_squat_pose(angle: float, torso_lean: float = 0.0, timestamp: int = 1_000) -> dict[str, Any]:
    pose = pose_shell()
    pose["timestamp"] = timestamp
    set_joint_angle(pose, "left_hip", "left_knee", "left_ankle", angle, 0.4, 0.58)
    set_joint_angle(pose, "right_hip", "right_knee", "right_ankle", angle, 0.6, 0.58)
    hip_mid_x = 0.5
    shoulder_shift = math.tan(math.radians(torso_lean)) * 0.18
    set_point(pose, "left_shoulder", 0.46 + shoulder_shift, 0.30)
    set_point(pose, "right_shoulder", 0.54 + shoulder_shift, 0.30)
    set_point(pose, "nose", 0.5 + shoulder_shift, 0.22)
    return pose


def make_pushup_pose(
    elbow_angle: float,
    *,
    alignment: float = 180.0,
    timestamp: int = 1_000,
) -> dict[str, Any]:
    pose = pose_shell()
    pose["timestamp"] = timestamp
    set_point(pose, "left_shoulder", 0.34, 0.50)
    set_point(pose, "right_shoulder", 0.36, 0.50)
    set_point(pose, "left_hip", 0.49, 0.50)
    set_point(pose, "right_hip", 0.51, 0.50)
    set_point(pose, "left_ankle", 0.64, 0.50)
    set_point(pose, "right_ankle", 0.66, 0.50)
    if alignment < 170:
        set_point(pose, "left_hip", 0.49, 0.72)
        set_point(pose, "right_hip", 0.51, 0.72)
    set_point(pose, "nose", 0.30, 0.48)
    set_joint_angle(pose, "left_shoulder", "left_elbow", "left_wrist", elbow_angle, 0.40, 0.62)
    set_joint_angle(pose, "right_shoulder", "right_elbow", "right_wrist", elbow_angle, 0.46, 0.62)
    return pose


def make_lunge_pose(
    front_angle: float,
    back_angle: float | None = None,
    *,
    torso_lean: float = 0.0,
    timestamp: int = 1_000,
) -> dict[str, Any]:
    pose = pose_shell()
    pose["timestamp"] = timestamp
    if back_angle is None:
        back_angle = front_angle
    set_joint_angle(pose, "left_hip", "left_knee", "left_ankle", front_angle, 0.38, 0.58)
    set_joint_angle(pose, "right_hip", "right_knee", "right_ankle", back_angle, 0.62, 0.58)
    shift = math.tan(math.radians(torso_lean)) * 0.18
    set_point(pose, "left_shoulder", 0.46 + shift, 0.30)
    set_point(pose, "right_shoulder", 0.54 + shift, 0.30)
    set_point(pose, "nose", 0.5 + shift, 0.22)
    return pose
