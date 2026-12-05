"""Shared finite-state-machine logic for all supported exercises."""

from __future__ import annotations

import math
import statistics
from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ..models import Finding, MovementMeasurement
from ..scoring import clamp_score


@dataclass(frozen=True)
class _RepSample:
    measurement: MovementMeasurement
    frame_id: int | None
    timestamp: int | None


@dataclass(frozen=True)
class _RobustRep:
    measurement: MovementMeasurement
    frame_id: int | None
    timestamp: int | None
    filtered_jump_count: int
    valid_depth_frames: int
    data_reliable: bool


class MovementStateMachine(ABC):
    """Count a repetition only after a full down-to-up transition.

    Hysteresis is provided by separate down/up thresholds. A partial movement
    that never crosses both thresholds is therefore not counted.
    """

    exercise = ""
    down_threshold = 0.0
    up_threshold = 0.0
    max_angle_jump = 45.0
    robust_low_window = 5
    min_robust_samples = 3
    down_confirm_frames = 2
    min_down_hold_ms = 40
    up_confirm_frames = 3
    min_up_hold_ms = 100
    min_rep_interval_ms = 1200
    require_startup_confirmation = False
    startup_confirm_frames = 5
    min_startup_hold_ms = 150
    max_pose_gap_ms = 500

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.phase = "up"
        self.count = 0
        self.last_rep_score: int | None = None
        self.rep_scores: list[int] = []
        self.rep_history: list[dict[str, Any]] = []
        self._last_completed_at: int | None = None
        self._armed = not self.require_startup_confirmation
        self._startup_confirm_count = 0
        self._startup_confirm_started_at: int | None = None
        self._invalid_since: int | None = None
        self._deepest: MovementMeasurement | None = None
        self._rep_samples: list[_RepSample] = []
        self._rep_findings: dict[str, Finding] = {}
        self._down_confirm_count = 0
        self._down_confirm_started_at: int | None = None
        self._down_pending_samples: list[_RepSample] = []
        self._up_confirm_count = 0
        self._up_confirm_started_at: int | None = None
        self._timestamp: int | None = None

    def process(
        self,
        pose: Mapping[str, Any],
        frame_id: int | None = None,
    ) -> dict[str, Any]:
        timestamp = pose.get("timestamp")
        self._timestamp = timestamp if isinstance(timestamp, int) else None
        measurement = self._measure(pose)
        if not measurement.ready or measurement.primary_angle is None:
            cancelled = self._handle_pose_gap()
            self._reset_down_confirmation()
            self._reset_up_confirmation()
            reason = measurement.reason or "关键关节未完整进入画面"
            tips = [reason]
            issues = ["POSE_NOT_READY"]
            if cancelled:
                tips.append(
                    f"关键点丢失超过{self.max_pose_gap_ms}ms，本次动作已取消，请重新进入起始姿势"
                )
                issues.append("REP_CANCELLED_POSE_GAP")
            return self._result(
                reason=reason,
                tips=tips,
                issues=issues,
                metrics=measurement.metrics,
                ready=False,
                score=self.last_rep_score or 0,
            )
        pose_gap_cancelled = self._handle_pose_gap()
        self._invalid_since = None

        rep_completed = False
        rep_score: int | None = None
        rep_index: int | None = None
        angle = measurement.primary_angle
        started_down = False
        result_metrics = measurement.metrics
        result_issues = [item.code for item in measurement.findings]

        if self.phase == "up":
            if not self._armed:
                self._update_startup_confirmation(measurement)
            elif self._can_enter_down(measurement):
                if self._confirm_down(measurement, frame_id):
                    self.phase = "down"
                    self._start_rep(
                        measurement,
                        frame_id,
                        initial_samples=self._down_pending_samples,
                    )
                    started_down = True
            else:
                self._reset_down_confirmation()
        elif self.phase == "down":
            if self._confirm_up(measurement):
                if (
                    self._last_completed_at is not None
                    and self._timestamp is not None
                    and self._timestamp - self._last_completed_at
                    < self.min_rep_interval_ms
                ):
                    self.phase = "up"
                    self._deepest = None
                    self._rep_samples = []
                    self._rep_findings = {}
                    self._reset_down_confirmation()
                    self._reset_up_confirmation()
                    return self._result(
                        reason="",
                        tips=[item.message for item in measurement.findings],
                        issues=[item.code for item in measurement.findings],
                        metrics=measurement.metrics,
                        ready=True,
                        score=self._live_score(measurement),
                    )
                robust = self._robust_rep()
                rep_findings = {
                    item.code: item
                    for item in self._findings_for_rep(robust.measurement)
                }
                if not robust.data_reliable:
                    rep_findings["POSE_DATA_INSUFFICIENT"] = Finding(
                        "POSE_DATA_INSUFFICIENT",
                        "下蹲阶段有效关键点帧不足，请调整取景后重做本组",
                        0,
                    )
                rep_score = self._score_rep(robust.measurement, rep_findings)
                self.count += 1
                rep_index = self.count
                self._last_completed_at = self._timestamp
                rep_tips = [item.message for item in rep_findings.values()]
                if not rep_tips:
                    rep_tips = (
                        ["动作完成标准，继续保持"]
                        if rep_score >= 80
                        else ["动作完成质量偏低，请检查动作幅度和左右平衡"]
                    )
                self.rep_scores.append(rep_score)
                self.last_rep_score = rep_score
                self.rep_history.append(
                    {
                        "index": rep_index,
                        "timestamp": self._timestamp,
                        "score": rep_score,
                        "score_penalty": 100 - rep_score,
                        "lowest_angle": round(
                            robust.measurement.primary_angle or 0.0, 1
                        ),
                        "lowest_frame_id": robust.frame_id,
                        "lowest_timestamp": robust.timestamp,
                        "metrics": self._rounded_metrics(robust.measurement.metrics),
                        "score_components": {
                            key: round(value, 1)
                            for key, value in robust.measurement.score_components.items()
                        },
                        "issues": [item.code for item in rep_findings.values()],
                        "tips": list(rep_tips),
                        "filtered_jump_count": robust.filtered_jump_count,
                        "valid_depth_frames": robust.valid_depth_frames,
                        "data_reliable": robust.data_reliable,
                    }
                )
                self.phase = "up"
                self._deepest = None
                self._rep_samples = []
                self._rep_findings = {}
                self._reset_down_confirmation()
                self._reset_up_confirmation()
                rep_completed = True
                result_metrics = robust.measurement.metrics
                result_issues = [item.code for item in rep_findings.values()]

        if self.phase == "down" and not rep_completed and not started_down:
            self._track_rep(measurement, frame_id)

        if rep_completed:
            tips = self.rep_history[-1]["tips"]
            score = rep_score or 0
        else:
            tips = [item.message for item in measurement.findings]
            score = self._live_score(measurement)
        if pose_gap_cancelled:
            tips.append(
                f"关键点丢失超过{self.max_pose_gap_ms}ms，本次动作已取消，请重新进入起始姿势"
            )
            result_issues = [
                *result_issues,
                "REP_CANCELLED_POSE_GAP",
            ]

        return self._result(
            reason="",
            tips=tips,
            issues=result_issues,
            metrics=result_metrics,
            ready=True,
            score=score,
            rep_completed=rep_completed,
            rep_score=rep_score,
            rep_index=rep_index,
        )

    def _start_rep(
        self,
        measurement: MovementMeasurement,
        frame_id: int | None,
        initial_samples: list[_RepSample] | None = None,
    ) -> None:
        self._deepest = measurement
        self._rep_samples = list(initial_samples or [])
        self._rep_findings = {}
        self._reset_up_confirmation()
        if not self._rep_samples:
            self._track_rep(measurement, frame_id)

    def _reset_up_confirmation(self) -> None:
        self._up_confirm_count = 0
        self._up_confirm_started_at = None

    def _reset_startup_confirmation(self) -> None:
        self._startup_confirm_count = 0
        self._startup_confirm_started_at = None

    def _is_reliable_startup_pose(
        self,
        measurement: MovementMeasurement,
    ) -> bool:
        return self._can_return_up(measurement)

    def _update_startup_confirmation(
        self,
        measurement: MovementMeasurement,
    ) -> bool:
        if not self._is_reliable_startup_pose(measurement):
            self._reset_startup_confirmation()
            return False
        if self._startup_confirm_count == 0:
            self._startup_confirm_started_at = self._timestamp
        self._startup_confirm_count += 1
        held_ms = (
            self._timestamp - self._startup_confirm_started_at
            if self._timestamp is not None
            and self._startup_confirm_started_at is not None
            else 0
        )
        if (
            self._startup_confirm_count >= self.startup_confirm_frames
            and held_ms >= self.min_startup_hold_ms
        ):
            self._armed = True
            self._reset_startup_confirmation()
            return True
        return False

    def _handle_pose_gap(self) -> bool:
        if self.phase != "down" or self._timestamp is None:
            return False
        if self._invalid_since is None:
            self._invalid_since = self._timestamp
            return False
        if self._timestamp - self._invalid_since < self.max_pose_gap_ms:
            return False

        self.phase = "up"
        self._deepest = None
        self._rep_samples = []
        self._rep_findings = {}
        self._reset_down_confirmation()
        self._reset_up_confirmation()
        self._reset_startup_confirmation()
        self._armed = not self.require_startup_confirmation
        self._after_rep_cancelled()
        return True

    def _after_rep_cancelled(self) -> None:
        """Hook for exercise-specific state that must be recalibrated."""

    def _reset_down_confirmation(self) -> None:
        self._down_confirm_count = 0
        self._down_confirm_started_at = None
        self._down_pending_samples = []

    def _confirm_down(
        self,
        measurement: MovementMeasurement,
        frame_id: int | None,
    ) -> bool:
        if self._down_confirm_count == 0:
            self._down_confirm_started_at = self._timestamp
        self._down_pending_samples.append(
            _RepSample(
                measurement=measurement,
                frame_id=frame_id,
                timestamp=self._timestamp,
            )
        )
        self._down_confirm_count += 1
        held_ms = (
            self._timestamp - self._down_confirm_started_at
            if self._timestamp is not None
            and self._down_confirm_started_at is not None
            else 0
        )
        return (
            self._down_confirm_count >= self.down_confirm_frames
            and held_ms >= self.min_down_hold_ms
        )

    def _can_enter_down(self, measurement: MovementMeasurement) -> bool:
        return bool(
            measurement.primary_angle is not None
            and measurement.primary_angle <= self.down_threshold
        )

    def _confirm_up(self, measurement: MovementMeasurement) -> bool:
        if not self._can_return_up(measurement):
            self._reset_up_confirmation()
            return False
        if self._up_confirm_count == 0:
            self._up_confirm_started_at = self._timestamp
        self._up_confirm_count += 1
        held_ms = (
            self._timestamp - self._up_confirm_started_at
            if self._timestamp is not None
            and self._up_confirm_started_at is not None
            else 0
        )
        return (
            self._up_confirm_count >= self.up_confirm_frames
            and held_ms >= self.min_up_hold_ms
        )

    def _track_rep(
        self,
        measurement: MovementMeasurement,
        frame_id: int | None,
    ) -> None:
        if measurement.ready and self._should_track_measurement(measurement):
            self._rep_samples.append(
                _RepSample(
                    measurement=measurement,
                    frame_id=frame_id,
                    timestamp=self._timestamp,
                )
            )
        if (
            self._deepest is None
            or measurement.primary_angle is not None
            and self._deepest.primary_angle is not None
            and measurement.primary_angle < self._deepest.primary_angle
        ):
            self._deepest = measurement

    def _should_track_measurement(
        self,
        measurement: MovementMeasurement,
    ) -> bool:
        return bool(
            measurement.primary_angle is not None
            and measurement.primary_angle <= self.down_threshold
        )

    def _robust_rep(self) -> _RobustRep:
        """Build a repetition score from a robust bottom-stage sample.

        A three-sample median suppresses isolated tracking spikes. The lowest
        five remaining angle samples are then selected and their median is
        used as the representative bottom angle. This avoids letting one bad
        MediaPipe frame decide the entire repetition score.
        """

        samples = self._rep_samples
        if not samples:
            fallback = self._deepest
            if fallback is None:
                raise RuntimeError("cannot score a repetition without measurements")
            return _RobustRep(
                measurement=fallback,
                frame_id=None,
                timestamp=self._timestamp,
                filtered_jump_count=0,
                valid_depth_frames=len(samples),
                data_reliable=len(samples) >= self.min_robust_samples,
            )

        angles = [
            float(sample.measurement.primary_angle)
            for sample in samples
            if sample.measurement.primary_angle is not None
        ]
        candidates: list[tuple[int, float]] = []
        filtered_jump_count = 0
        for index, raw_angle in enumerate(angles):
            if len(angles) >= 3:
                start = min(max(0, index - 1), len(angles) - 3)
            else:
                start = 0
            stop = min(len(angles), start + 3)
            local_median = statistics.median(angles[start:stop])
            if abs(raw_angle - local_median) > self.max_angle_jump:
                filtered_jump_count += 1
                continue
            candidates.append((index, local_median))
        if not candidates:
            candidates = [(index, angle) for index, angle in enumerate(angles)]

        selected = sorted(candidates, key=lambda item: item[1])[
            : self.robust_low_window
        ]
        robust_angle = statistics.median(item[1] for item in selected)
        representative_index, _ = min(
            selected,
            key=lambda item: abs(item[1] - robust_angle),
        )
        representative = samples[representative_index]

        metrics: dict[str, Any] = dict(representative.measurement.metrics)
        for key in metrics:
            values = []
            for sample_index, _ in selected:
                value = samples[sample_index].measurement.metrics.get(key)
                if (
                    isinstance(value, (int, float))
                    and not isinstance(value, bool)
                    and math.isfinite(value)
                ):
                    values.append(float(value))
            if values:
                metrics[key] = statistics.median(values)
        metrics[representative.measurement.primary_metric] = robust_angle

        components: dict[str, float] = {}
        component_keys = {
            key
            for sample_index, _ in selected
            for key in samples[sample_index].measurement.score_components
        }
        for key in component_keys:
            values = [
                float(samples[sample_index].measurement.score_components[key])
                for sample_index, _ in selected
                if key in samples[sample_index].measurement.score_components
            ]
            if values:
                components[key] = statistics.median(values)

        quality = statistics.median(
            samples[sample_index].measurement.quality_score
            for sample_index, _ in selected
        )
        robust_measurement = MovementMeasurement(
            ready=True,
            primary_angle=robust_angle,
            primary_metric=representative.measurement.primary_metric,
            metrics=metrics,
            findings=representative.measurement.findings,
            quality_score=quality,
            score_components=components,
        )
        quality, components = self._score_robust_measurement(robust_measurement)
        robust_measurement.quality_score = quality
        robust_measurement.score_components = components
        return _RobustRep(
            measurement=robust_measurement,
            frame_id=representative.frame_id,
            timestamp=representative.timestamp,
            filtered_jump_count=filtered_jump_count,
            valid_depth_frames=len(samples),
            data_reliable=len(samples) >= self.min_robust_samples,
        )

    def _findings_for_rep(
        self,
        measurement: MovementMeasurement,
    ) -> tuple[Finding, ...]:
        return measurement.findings

    def _score_robust_measurement(
        self,
        measurement: MovementMeasurement,
    ) -> tuple[float, dict[str, float]]:
        return measurement.quality_score, dict(measurement.score_components)

    def _result(
        self,
        *,
        reason: str,
        tips: list[str],
        issues: list[str],
        metrics: Mapping[str, Any],
        ready: bool,
        score: int | float,
        rep_completed: bool = False,
        rep_score: int | None = None,
        rep_index: int | None = None,
    ) -> dict[str, Any]:
        return {
            "exercise": self.exercise,
            "phase": self.phase,
            "count": self.count,
            "score": clamp_score(float(score)),
            "tips": tips,
            "rep_completed": rep_completed,
            "rep_score": rep_score,
            "rep_index": rep_index,
            "ready": ready,
            "reason": reason,
            "metrics": self._rounded_metrics(metrics),
            "issues": issues,
        }

    @staticmethod
    def _rounded_metrics(metrics: Mapping[str, Any]) -> dict[str, Any]:
        rounded: dict[str, Any] = {}
        for key, value in metrics.items():
            if isinstance(value, float):
                rounded[key] = round(value, 1)
            else:
                rounded[key] = value
        return rounded

    def _can_return_up(self, measurement: MovementMeasurement) -> bool:
        return bool(
            measurement.primary_angle is not None
            and measurement.primary_angle >= self.up_threshold
        )

    @abstractmethod
    def _measure(self, pose: Mapping[str, Any]) -> MovementMeasurement:
        raise NotImplementedError

    @abstractmethod
    def _live_score(self, measurement: MovementMeasurement) -> float:
        raise NotImplementedError

    @abstractmethod
    def _score_rep(
        self,
        deepest: MovementMeasurement,
        findings: Mapping[str, Finding],
    ) -> int:
        raise NotImplementedError
