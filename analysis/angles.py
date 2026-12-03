"""Joint-angle helpers for the pose packet produced by member A."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

import numpy as np

Point = np.ndarray


def _frame_size(pose: Mapping[str, Any]) -> tuple[float, float]:
    width = pose.get("frame_width", 1)
    height = pose.get("frame_height", 1)
    if (
        isinstance(width, bool)
        or isinstance(height, bool)
        or not isinstance(width, (int, float))
        or not isinstance(height, (int, float))
        or not math.isfinite(width)
        or not math.isfinite(height)
        or width <= 0
        or height <= 0
    ):
        raise ValueError("frame_width and frame_height must be positive numbers")
    return float(width), float(height)


def landmark_point(pose: Mapping[str, Any], name: str) -> Point | None:
    """Return a valid landmark in pixel coordinates.

    A normalises x/y by image width/height. Angles are calculated in pixel
    space so non-square camera frames do not distort the result.
    """

    if not isinstance(pose, Mapping):
        return None
    landmarks = pose.get("landmarks")
    if not isinstance(landmarks, Mapping):
        return None
    landmark = landmarks.get(name)
    if not isinstance(landmark, Mapping) or landmark.get("valid") is not True:
        return None
    x = landmark.get("x")
    y = landmark.get("y")
    if (
        isinstance(x, bool)
        or isinstance(y, bool)
        or not isinstance(x, (int, float))
        or not isinstance(y, (int, float))
        or not math.isfinite(x)
        or not math.isfinite(y)
    ):
        return None
    width, height = _frame_size(pose)
    return np.array((float(x) * width, float(y) * height), dtype=float)


def angle_between_points(first: Point, vertex: Point, third: Point) -> float | None:
    """Calculate the inner angle first-vertex-third in degrees."""

    left = np.asarray(first, dtype=float) - np.asarray(vertex, dtype=float)
    right = np.asarray(third, dtype=float) - np.asarray(vertex, dtype=float)
    left_length = float(np.linalg.norm(left))
    right_length = float(np.linalg.norm(right))
    if left_length <= 1e-9 or right_length <= 1e-9:
        return None
    cosine = float(np.dot(left, right) / (left_length * right_length))
    return float(np.degrees(np.arccos(np.clip(cosine, -1.0, 1.0))))


def landmark_angle(
    pose: Mapping[str, Any], first: str, vertex: str, third: str
) -> float | None:
    """Calculate an angle from three named pose landmarks."""

    points = [landmark_point(pose, name) for name in (first, vertex, third)]
    if any(point is None for point in points):
        return None
    return angle_between_points(points[0], points[1], points[2])


def pair_midpoint(
    pose: Mapping[str, Any], first: str, second: str
) -> Point | None:
    """Return the midpoint of two valid landmarks, or None."""

    left = landmark_point(pose, first)
    right = landmark_point(pose, second)
    if left is None or right is None:
        return None
    return (left + right) / 2.0


def angle_from_vertical(top: Point, bottom: Point) -> float | None:
    """Return absolute lean from vertical in degrees (0 means upright)."""

    vector = np.asarray(bottom, dtype=float) - np.asarray(top, dtype=float)
    if float(np.linalg.norm(vector)) <= 1e-9:
        return None
    return float(np.degrees(np.arctan2(abs(float(vector[0])), abs(float(vector[1])))))


def body_alignment_angle(pose: Mapping[str, Any]) -> float | None:
    """Angle at the hip formed by shoulder-hip-ankle midpoints.

    A value near 180 degrees indicates a straight shoulder-hip-ankle line.
    If only one body side is visible, that side is used as a fallback, which
    keeps side-view push-up detection usable when the far side is occluded.
    """

    shoulder = pair_midpoint(pose, "left_shoulder", "right_shoulder")
    hip = pair_midpoint(pose, "left_hip", "right_hip")
    ankle = pair_midpoint(pose, "left_ankle", "right_ankle")
    if shoulder is not None and hip is not None and ankle is not None:
        return angle_between_points(shoulder, hip, ankle)
    for side in ("left", "right"):
        side_alignment = landmark_angle(
            pose,
            f"{side}_shoulder",
            f"{side}_hip",
            f"{side}_ankle",
        )
        if side_alignment is not None:
            return side_alignment
    return None


def horizontal_distance(
    pose: Mapping[str, Any], first: str, second: str
) -> float | None:
    """Absolute horizontal landmark distance in pixels."""

    left = landmark_point(pose, first)
    right = landmark_point(pose, second)
    if left is None or right is None:
        return None
    return abs(float(left[0] - right[0]))
