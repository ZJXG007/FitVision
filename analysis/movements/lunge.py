"""Lunge measurement, correction, and repetition state machine."""

from __future__ import annotations

from collections.abc import Mapping

from ..angles import angle_from_vertical, landmark_angle, landmark_point, pair_midpoint
from ..models import Finding, MovementMeasurement
from ..scoring import clamp_score, score_in_range, score_low_is_better, weighted_score
from .base import MovementStateMachine


class LungeAnalyzer(MovementStateMachine):
    exercise = "lunge"
    down_threshold = 110.0
    up_threshold = 158.0

    def _measure(self, pose: Mapping[str, Any]) -> MovementMeasurement:
        left = landmark_angle(pose, "left_hip", "left_knee", "left_ankle")
        right = landmark_angle(pose, "right_hip", "right_knee", "right_ankle")
        if left is None and right is None:
            return MovementMeasurement(
                ready=False,
                reason="髋、膝、踝关键点不完整，请让双腿完整进入画面",
            )

        candidates = [(value, side) for value, side in ((left, "left"), (right, "right")) if value is not None]
        primary, lead_side = min(candidates, key=lambda item: item[0])

        shoulder = pair_midpoint(pose, "left_shoulder", "right_shoulder")
        hip = pair_midpoint(pose, "left_hip", "right_hip")
        torso_lean = (
            angle_from_vertical(shoulder, hip)
            if shoulder is not None and hip is not None
            else None
        )
        lead_knee = landmark_point(pose, f"{lead_side}_knee")
        lead_ankle = landmark_point(pose, f"{lead_side}_ankle")
        shin_lean = (
            angle_from_vertical(lead_knee, lead_ankle)
            if lead_knee is not None and lead_ankle is not None
            else None
        )

        findings: list[Finding] = []
        if 105 < primary <= 115:
            findings.append(
                Finding("LUNGE_DEPTH_SHALLOW", "弓步下蹲略浅，前膝继续弯曲到舒适深度", 11)
            )
        if torso_lean is not None and torso_lean > 30:
            findings.append(
                Finding("LUNGE_TORSO_LEAN", "上身过度前倾，保持躯干直立并收紧核心", 12)
            )
        if shin_lean is not None and primary <= 120 and shin_lean > 38:
            findings.append(
                Finding("LUNGE_KNEE_FORWARD", "前膝前移过多，尽量让小腿接近垂直", 10)
            )

        depth = score_in_range(primary, 85, 100, 45)
        posture = score_low_is_better(torso_lean, 18, 35)
        shin = score_low_is_better(shin_lean, 30, 35)
        quality = weighted_score(
            depth=(depth, 0.58),
            posture=(posture, 0.27),
            shin=(shin, 0.15),
        )
        return MovementMeasurement(
            ready=True,
            primary_angle=primary,
            primary_metric="front_knee_angle",
            metrics={
                "front_knee_angle": primary,
                "left_knee_angle": left,
                "right_knee_angle": right,
                "lead_side": lead_side,
                "torso_lean_degrees": torso_lean,
                "shin_lean_degrees": shin_lean,
            },
            findings=tuple(findings),
            quality_score=quality,
            score_components={
                "depth": depth,
                "posture": posture,
                "shin": shin,
            },
        )

    def _can_return_up(self, measurement: MovementMeasurement) -> bool:
        left = measurement.metrics.get("left_knee_angle")
        right = measurement.metrics.get("right_knee_angle")
        angles = [value for value in (left, right) if isinstance(value, (int, float))]
        return bool(angles and min(angles) >= self.up_threshold)

    def _live_score(self, measurement: MovementMeasurement) -> float:
        if self.phase == "down":
            return measurement.quality_score
        penalty = sum(item.penalty for item in measurement.findings)
        return max(40.0, 100.0 - penalty)

    def _score_rep(
        self,
        deepest: MovementMeasurement,
        findings: Mapping[str, Finding],
    ) -> int:
        consistency_penalty = min(15, max(0, len(findings) - 2) * 4)
        return clamp_score(deepest.quality_score - consistency_penalty)

    def _score_robust_measurement(
        self,
        measurement: MovementMeasurement,
    ) -> tuple[float, dict[str, float]]:
        metrics = measurement.metrics
        primary = measurement.primary_angle
        if primary is None:
            return measurement.quality_score, dict(measurement.score_components)
        torso_lean = metrics.get("torso_lean_degrees")
        shin_lean = metrics.get("shin_lean_degrees")
        depth = score_in_range(primary, 85, 100, 45)
        posture = score_low_is_better(torso_lean, 18, 35)
        shin = score_low_is_better(shin_lean, 30, 35)
        components = {
            "depth": depth,
            "posture": posture,
            "shin": shin,
        }
        quality = weighted_score(
            depth=(depth, 0.58),
            posture=(posture, 0.27),
            shin=(shin, 0.15),
        )
        return quality, components
