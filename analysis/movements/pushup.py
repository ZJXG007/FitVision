"""Push-up measurement, correction, and repetition state machine."""

from __future__ import annotations

from collections.abc import Mapping

from ..angles import body_alignment_angle, landmark_angle, landmark_point
from ..models import Finding, MovementMeasurement
from ..scoring import clamp_score, score_in_range, weighted_score
from .base import MovementStateMachine


class PushupAnalyzer(MovementStateMachine):
    exercise = "pushup"
    down_threshold = 145.0
    up_threshold = 145.0
    require_startup_confirmation = True
    entry_elbow_threshold = 115.0
    preferred_up_elbow_threshold = 145.0
    min_shoulder_drop_ratio = 0.65

    def reset(self) -> None:
        super().reset()
        self._standing_shoulder_height: float | None = None
        self._low_shoulder_frames = 0

    @staticmethod
    def _arm_confidence(pose: Mapping[str, Any], side: str) -> float:
        landmarks = pose.get("landmarks", {})
        values: list[float] = []
        for joint in ("shoulder", "elbow", "wrist"):
            point = landmarks.get(f"{side}_{joint}")
            if not isinstance(point, Mapping) or point.get("valid") is not True:
                return -1.0
            visibility = point.get("visibility")
            if not isinstance(visibility, (int, float)):
                return -1.0
            values.append(float(visibility))
        return min(values) if values else -1.0

    def _can_enter_down(self, measurement: MovementMeasurement) -> bool:
        height = measurement.metrics.get("shoulder_height")
        angle = measurement.primary_angle
        if height is None or angle is None:
            return False
        self._update_standing_height(measurement)
        standing = self._standing_shoulder_height
        if standing is None:
            return angle <= 100.0

        if height <= self.min_shoulder_drop_ratio * standing:
            self._low_shoulder_frames += 1
        else:
            self._low_shoulder_frames = 0
        if (
            self._low_shoulder_frames >= 3
            or (
                angle <= self.entry_elbow_threshold
                and height <= 0.85 * standing
            )
        ):
            self._low_shoulder_frames = 0
            return True
        return False

    def _is_reliable_startup_pose(
        self,
        measurement: MovementMeasurement,
    ) -> bool:
        angle = measurement.primary_angle
        alignment = measurement.metrics.get("body_alignment_angle")
        height = measurement.metrics.get("shoulder_height")
        confidence = measurement.metrics.get("arm_confidence")
        if (
            angle is None
            or angle < self.preferred_up_elbow_threshold
            or alignment is None
            or alignment < 155
            or height is None
            or height <= 0
            or confidence is None
            or confidence < 0.6
        ):
            return False
        self._update_standing_height(measurement)
        return True

    def _update_standing_height(
        self,
        measurement: MovementMeasurement,
    ) -> None:
        height = measurement.metrics.get("shoulder_height")
        angle = measurement.primary_angle
        if height is None or angle is None or angle < self.preferred_up_elbow_threshold:
            return
        standing = self._standing_shoulder_height
        if height > 0 and (standing is None or height >= 0.88 * standing):
            self._standing_shoulder_height = (
                height if standing is None else 0.95 * standing + 0.05 * height
            )

    def _after_rep_cancelled(self) -> None:
        self._standing_shoulder_height = None
        self._low_shoulder_frames = 0

    def _can_return_up(self, measurement: MovementMeasurement) -> bool:
        height = measurement.metrics.get("shoulder_height")
        angle = measurement.primary_angle
        if angle is None:
            return False
        standing = self._standing_shoulder_height
        angle_restored = angle >= self.preferred_up_elbow_threshold
        height_restored = (
            standing is not None
            and height is not None
            and height >= 0.88 * standing
        )
        return angle_restored or height_restored

    def _should_track_measurement(
        self,
        measurement: MovementMeasurement,
    ) -> bool:
        return measurement.primary_angle is not None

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
        left_confidence = self._arm_confidence(pose, "left")
        right_confidence = self._arm_confidence(pose, "right")
        if left is not None and (right is None or left_confidence >= right_confidence):
            primary = left
            reliable_arm = "left"
            confidence = left_confidence
        elif right is not None:
            primary = right
            reliable_arm = "right"
            confidence = right_confidence
        else:
            return MovementMeasurement(
                ready=False,
                reason="肩、肘、腕关键点不完整，请让上半身完整进入画面",
            )
        difference = abs(left - right) if left is not None and right is not None else None

        shoulder = landmark_point(pose, f"{reliable_arm}_shoulder")
        wrist = landmark_point(pose, f"{reliable_arm}_wrist")
        frame_height = pose.get("frame_height")
        shoulder_height = (
            abs(float(wrist[1] - shoulder[1])) / float(frame_height)
            if shoulder is not None
            and wrist is not None
            and isinstance(frame_height, (int, float))
            and frame_height > 0
            else None
        )
        shoulder_height_ratio = (
            shoulder_height / self._standing_shoulder_height
            if shoulder_height is not None
            and self._standing_shoulder_height is not None
            and self._standing_shoulder_height > 0
            else None
        )

        findings = self._findings_for_values(primary, alignment, difference)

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
                "reliable_arm": reliable_arm,
                "arm_confidence": confidence,
                "shoulder_height": shoulder_height,
                "shoulder_height_ratio": shoulder_height_ratio,
            },
            findings=tuple(findings),
            quality_score=quality,
            score_components={
                "depth": depth,
                "straightness": straightness,
                "symmetry": symmetry,
            },
        )

    @staticmethod
    def _findings_for_values(
        primary: float,
        alignment: float,
        difference: float | None,
    ) -> list[Finding]:
        findings: list[Finding] = []
        if 95 < primary <= 145:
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
        return findings

    def _findings_for_rep(
        self,
        measurement: MovementMeasurement,
    ) -> tuple[Finding, ...]:
        primary = measurement.primary_angle
        alignment = measurement.metrics.get("body_alignment_angle")
        if primary is None or alignment is None:
            return measurement.findings
        return tuple(
            self._findings_for_values(
                primary,
                alignment,
                measurement.metrics.get("elbow_difference"),
            )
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
