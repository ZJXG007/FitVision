"""Squat measurement, correction, and repetition state machine."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from ..angles import (
    angle_from_vertical,
    horizontal_distance,
    landmark_angle,
    pair_midpoint,
)
from ..models import Finding, MovementMeasurement
from ..scoring import clamp_score, score_in_range, score_low_is_better, weighted_score
from .base import MovementStateMachine


class SquatAnalyzer(MovementStateMachine):
    exercise = "squat"
    down_threshold = 110.0
    up_threshold = 158.0

    def reset(self) -> None:
        super().reset()
        self._standing_hip_height: float | None = None
        self._low_hip_frames = 0

    def _can_enter_down(self, measurement: MovementMeasurement) -> bool:
        height = measurement.metrics.get("hip_height")
        angle_down = super()._can_enter_down(measurement)
        if height is None or measurement.primary_angle is None:
            return angle_down
        standing = self._standing_hip_height
        if measurement.primary_angle >= self.up_threshold and height > 0:
            if standing is None or height >= 0.88 * standing:
                self._standing_hip_height = (
                    height if standing is None else 0.95 * standing + 0.05 * height
                )
        if standing is None:
            return angle_down

        # From the front, the projected knee angle can stay nearly straight
        # even when the hips visibly descend. Require sustained vertical motion.
        if height <= 0.60 * standing:
            self._low_hip_frames += 1
        else:
            self._low_hip_frames = 0
        if self._low_hip_frames >= 3 or (angle_down and height <= 0.80 * standing):
            self._low_hip_frames = 0
            return True
        return False

    def _can_return_up(self, measurement: MovementMeasurement) -> bool:
        height = measurement.metrics.get("hip_height")
        standing = self._standing_hip_height
        return super()._can_return_up(measurement) and (
            standing is None or height is None or height >= 0.88 * standing
        )

    def _measure(self, pose: Mapping[str, Any]) -> MovementMeasurement:
        left = landmark_angle(pose, "left_hip", "left_knee", "left_ankle")
        right = landmark_angle(pose, "right_hip", "right_knee", "right_ankle")
        if left is None or right is None:
            self._low_hip_frames = 0
            return MovementMeasurement(
                ready=False,
                reason="左右腿髋、膝、踝关键点需同时有效，请调整取景让双腿完整入镜",
            )
        primary = min(left, right)
        difference = abs(left - right)

        shoulder = pair_midpoint(pose, "left_shoulder", "right_shoulder")
        hip = pair_midpoint(pose, "left_hip", "right_hip")
        ankles = pair_midpoint(pose, "left_ankle", "right_ankle")
        frame_height = pose.get("frame_height")
        hip_height = (
            float(ankles[1] - hip[1]) / frame_height
            if hip is not None and ankles is not None
            and isinstance(frame_height, (int, float)) and frame_height > 0
            else None
        )
        torso_lean = (
            angle_from_vertical(shoulder, hip)
            if shoulder is not None and hip is not None
            else None
        )

        knee_separation = horizontal_distance(pose, "left_knee", "right_knee")
        ankle_separation = horizontal_distance(pose, "left_ankle", "right_ankle")
        knee_ratio = (
            knee_separation / ankle_separation
            if knee_separation is not None
            and ankle_separation is not None
            and ankle_separation > 1.0
            else None
        )

        findings = self._findings_for_values(
            primary,
            difference,
            torso_lean,
            knee_ratio,
        )

        depth = score_in_range(primary, 85, 100, 45)
        posture = score_low_is_better(torso_lean, 18, 35)
        symmetry = 100.0 if difference is None else max(0.0, 100.0 - difference / 50.0 * 100.0)
        knee_tracking = 100.0 if knee_ratio is None or knee_ratio >= 0.8 else max(
            0.0, (knee_ratio - 0.55) / 0.25 * 100.0
        )
        quality = weighted_score(
            depth=(depth, 0.58),
            posture=(posture, 0.22),
            symmetry=(symmetry, 0.12),
            knee_tracking=(knee_tracking, 0.08),
        )
        metrics = {
            "knee_angle": primary,
            "left_knee_angle": left,
            "right_knee_angle": right,
            "knee_difference": difference,
            "torso_lean_degrees": torso_lean,
            "knee_ankle_width_ratio": knee_ratio,
            "hip_height": hip_height,
        }
        return MovementMeasurement(
            ready=True,
            primary_angle=primary,
            primary_metric="knee_angle",
            metrics=metrics,
            findings=tuple(findings),
            quality_score=quality,
            score_components={
                "depth": depth,
                "posture": posture,
                "symmetry": symmetry,
                "knee_tracking": knee_tracking,
            },
        )

    @staticmethod
    def _findings_for_values(
        primary: float,
        difference: float | None,
        torso_lean: float | None,
        knee_ratio: float | None,
    ) -> list[Finding]:
        findings: list[Finding] = []
        if 100 < primary <= 115:
            findings.append(
                Finding("SQUAT_DEPTH_SHALLOW", "下蹲深度不足，尝试让大腿接近平行地面", 12)
            )
        elif primary < 75:
            findings.append(
                Finding("SQUAT_DEPTH_EXCESSIVE", "下蹲过深，保持大腿约与地面平行", 10)
            )
        if difference is not None and difference > 20:
            findings.append(
                Finding("SQUAT_ASYMMETRY", "双腿屈曲不一致，保持两侧均衡发力", 10)
            )
        if torso_lean is not None and torso_lean > 35:
            findings.append(
                Finding("SQUAT_BACK_LEAN", "背部前倾明显，挺胸并保持脊柱中立", 14)
            )
        elif torso_lean is not None and torso_lean > 25:
            findings.append(
                Finding("SQUAT_BACK_LEAN_MILD", "上身略向前倾，注意收紧核心", 6)
            )
        if knee_ratio is not None and knee_ratio < 0.75:
            findings.append(
                Finding("SQUAT_KNEE_VALGUS", "双膝有内扣趋势，膝盖应与脚尖方向一致", 12)
            )
        return findings

    def _findings_for_rep(
        self,
        measurement: MovementMeasurement,
    ) -> tuple[Finding, ...]:
        metrics = measurement.metrics
        primary = measurement.primary_angle
        if primary is None:
            return measurement.findings
        return tuple(
            self._findings_for_values(
                primary,
                metrics.get("knee_difference"),
                metrics.get("torso_lean_degrees"),
                metrics.get("knee_ankle_width_ratio"),
            )
        )

    def _score_robust_measurement(
        self,
        measurement: MovementMeasurement,
    ) -> tuple[float, dict[str, float]]:
        metrics = measurement.metrics
        primary = measurement.primary_angle
        if primary is None:
            return measurement.quality_score, dict(measurement.score_components)
        difference = metrics.get("knee_difference")
        torso_lean = metrics.get("torso_lean_degrees")
        knee_ratio = metrics.get("knee_ankle_width_ratio")
        depth = score_in_range(primary, 85, 100, 45)
        posture = score_low_is_better(torso_lean, 18, 35)
        symmetry = (
            100.0
            if difference is None
            else max(0.0, 100.0 - difference / 50.0 * 100.0)
        )
        knee_tracking = (
            100.0
            if knee_ratio is None or knee_ratio >= 0.8
            else max(0.0, (knee_ratio - 0.55) / 0.25 * 100.0)
        )
        components = {
            "depth": depth,
            "posture": posture,
            "symmetry": symmetry,
            "knee_tracking": knee_tracking,
        }
        quality = weighted_score(
            depth=(depth, 0.58),
            posture=(posture, 0.22),
            symmetry=(symmetry, 0.12),
            knee_tracking=(knee_tracking, 0.08),
        )
        return quality, components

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
        # The deepest frame carries depth/posture metrics. Findings seen during
        # the movement add a small consistency penalty.
        consistency_penalty = min(15, max(0, len(findings) - 3) * 3)
        return clamp_score(deepest.quality_score - consistency_penalty)
