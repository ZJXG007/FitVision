"""Optional geometry-based exercise hint.

The WebSocket protocol explicitly selects an exercise when a training starts,
so this classifier is a supplementary demonstration rather than a source of
truth during an active counted set.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .angles import (
    angle_from_vertical,
    body_alignment_angle,
    landmark_angle,
    pair_midpoint,
)


def classify_exercise(pose: Mapping[str, Any]) -> dict[str, Any]:
    """Infer squat/pushup/lunge from a single pose packet.

    A horizontal torso strongly indicates a push-up. For upright poses, a
    meaningful left/right knee-angle difference suggests a lunge; otherwise
    squat is selected. Continuous UI selection should remain the authoritative
    exercise because one frame cannot distinguish every camera viewpoint.
    """

    shoulder = pair_midpoint(pose, "left_shoulder", "right_shoulder")
    hip = pair_midpoint(pose, "left_hip", "right_hip")
    torso_lean = angle_from_vertical(shoulder, hip) if shoulder is not None and hip is not None else None
    left_knee = landmark_angle(pose, "left_hip", "left_knee", "left_ankle")
    right_knee = landmark_angle(pose, "right_hip", "right_knee", "right_ankle")
    elbow_ready = (
        landmark_angle(pose, "left_shoulder", "left_elbow", "left_wrist") is not None
        and landmark_angle(pose, "right_shoulder", "right_elbow", "right_wrist") is not None
    )

    knee_difference = (
        abs(left_knee - right_knee)
        if left_knee is not None and right_knee is not None
        else None
    )
    alignment = body_alignment_angle(pose)

    if torso_lean is not None and torso_lean >= 45 and elbow_ready:
        confidence = min(99, 70 + int((torso_lean - 45) * 0.6))
        return {
            "exercise": "pushup",
            "confidence": confidence,
            "metrics": {
                "torso_from_vertical": round(torso_lean, 1),
                "body_alignment": round(alignment, 1) if alignment is not None else None,
            },
        }

    if torso_lean is not None and knee_difference is not None:
        exercise = "lunge" if knee_difference >= 20 else "squat"
        separation = max(0.0, min(25.0, knee_difference - 10.0))
        if exercise == "squat":
            separation = max(0.0, min(25.0, 20.0 - knee_difference))
        return {
            "exercise": exercise,
            "confidence": min(92, 67 + int(separation)),
            "metrics": {
                "torso_from_vertical": round(torso_lean, 1),
                "left_knee": round(left_knee, 1),
                "right_knee": round(right_knee, 1),
                "knee_difference": round(knee_difference, 1),
            },
        }

    return {
        "exercise": None,
        "confidence": 0,
        "metrics": {
            "torso_from_vertical": round(torso_lean, 1) if torso_lean is not None else None,
            "body_alignment": round(alignment, 1) if alignment is not None else None,
        },
    }
