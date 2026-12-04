"""Push-up measurement, correction, and repetition state machine."""

from __future__ import annotations

from collections.abc import Mapping

from ..angles import body_alignment_angle, landmark_angle
from ..models import Finding, MovementMeasurement
from ..scoring import clamp_score, score_in_range, weighted_score
from .base import MovementStateMachine


class PushupAnalyzer(MovementStateMachine):
    exercise = "pushup"
    down_threshold = 100.0
    up_threshold = 155.0

    def _measure(self, pose: Mapping[str, Any]) -> MovementMeasurement:
        left = landmark_angle(pose, "left_shoulder", "left_elbow", "left_wrist")
        right = landmark_angle(pose, "right_shoulder", "right_elbow", "right_wrist")
        alignment = body_alignment_angle(pose)
        if left is None and right is None:
            return MovementMeasurement(
                ready=False,
                reason="肩、肘、腕关键点不完整，请让上半身完整进入画面",
            )
        if alignment is None:
            return MovementMeasurement(
                ready=False,
                reason="无法判断身体直线，请让肩、髋、踝同时进入画面",
            )
        available = [value for value in (left, right) if value is not None]
        primary = sum(available) / len(available)
        difference = abs(left - right) if left is not None and right is not None else None

        findings: list[Finding] = []
        if 95 < primary <= 108:
            findings.append(
                Finding("PUSHUP_DEPTH_SHALLOW", "下放深度不足，胸部尽量接近地面", 12)
            )
        if alignment < 160:
            findings.append(
                Finding("PUSHUP_BODY_NOT_STRAIGHT", "身体未保持直线，收紧核心并夹紧臀部", 14)
            )
        if difference is not None and difference > 22:
            findings.append(
                Finding("PUSHUP_ARM_ASYMMETRY", "两侧手臂发力不一致，保持双肘对称", 9)
            )

        depth = score_in_range(primary, 80, 95, 40)
        straightness = score_in_range(alignment, 165, 180, 30)
        symmetry = 100.0 if difference is None else max(0.0, 100.0 - difference / 50.0 * 100.0)
        quality = weighted_score(
            depth=(depth, 0.5),
            straightness=(straightness, 0.35),
            symmetry=(symmetry, 0.15),
        )
        return MovementMeasurement(
            ready=True,
            primary_angle=primary,
            primary_metric="elbow_angle",
            metrics={
                "elbow_angle": primary,
                "left_elbow_angle": left,
                "right_elbow_angle": right,
                "elbow_difference": difference,
                "body_alignment_angle": alignment,
            },
            findings=tuple(findings),
            quality_score=quality,
            score_components={
                "depth": depth,
                "straightness": straightness,
                "symmetry": symmetry,
            },
        )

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
        alignment = metrics.get("body_alignment_angle")
        difference = metrics.get("elbow_difference")
        depth = score_in_range(primary, 80, 95, 40)
        straightness = score_in_range(alignment, 165, 180, 30)
        symmetry = (
            100.0
            if difference is None
            else max(0.0, 100.0 - difference / 50.0 * 100.0)
        )
        components = {
            "depth": depth,
            "straightness": straightness,
            "symmetry": symmetry,
        }
        quality = weighted_score(
            depth=(depth, 0.5),
            straightness=(straightness, 0.35),
            symmetry=(symmetry, 0.15),
        )
        return quality, components
