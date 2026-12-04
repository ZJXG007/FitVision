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

    def _measure(self, pose: Mapping[str, Any]) -> MovementMeasurement:
        left = landmark_angle(pose, "left_hip", "left_knee", "left_ankle")
        right = landmark_angle(pose, "right_hip", "right_knee", "right_ankle")
        if left is None and right is None:
            return MovementMeasurement(
                ready=False,
                reason="髋、膝、踝关键点不完整，请让双腿完整进入画面",
            )
        available = [value for value in (left, right) if value is not None]
        primary = min(available)
        difference = abs(left - right) if left is not None and right is not None else None

        shoulder = pair_midpoint(pose, "left_shoulder", "right_shoulder")
        hip = pair_midpoint(pose, "left_hip", "right_hip")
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
