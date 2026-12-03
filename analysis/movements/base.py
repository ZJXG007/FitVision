"""Shared finite-state-machine logic for all supported exercises."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import Any

from ..models import Finding, MovementMeasurement
from ..scoring import clamp_score


class MovementStateMachine(ABC):
    """Count a repetition only after a full down-to-up transition.

    Hysteresis is provided by separate down/up thresholds. A partial movement
    that never crosses both thresholds is therefore not counted.
    """

    exercise = ""
    down_threshold = 0.0
    up_threshold = 0.0

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.phase = "up"
        self.count = 0
        self.last_rep_score: int | None = None
        self.rep_scores: list[int] = []
        self.rep_history: list[dict[str, Any]] = []
        self._deepest: MovementMeasurement | None = None
        self._rep_findings: dict[str, Finding] = {}
        self._timestamp: int | None = None

    def process(self, pose: Mapping[str, Any]) -> dict[str, Any]:
        timestamp = pose.get("timestamp")
        self._timestamp = timestamp if isinstance(timestamp, int) else None
        measurement = self._measure(pose)
        if not measurement.ready or measurement.primary_angle is None:
            reason = measurement.reason or "关键关节未完整进入画面"
            return self._result(
                reason=reason,
                tips=[reason],
                issues=["POSE_NOT_READY"],
                metrics=measurement.metrics,
                ready=False,
                score=self.last_rep_score or 0,
            )

        rep_completed = False
        rep_score: int | None = None
        rep_index: int | None = None
        angle = measurement.primary_angle

        if self.phase == "up" and angle <= self.down_threshold:
            self.phase = "down"
            self._start_rep(measurement)
        elif self.phase == "down":
            self._track_rep(measurement)
            if self._can_return_up(measurement):
                deepest = self._deepest or measurement
                rep_score = self._score_rep(deepest, self._rep_findings)
                self.count += 1
                rep_index = self.count
                rep_tips = [item.message for item in self._rep_findings.values()]
                if not rep_tips:
                    rep_tips = ["动作完成标准，继续保持"]
                self.rep_scores.append(rep_score)
                self.last_rep_score = rep_score
                self.rep_history.append(
                    {
                        "index": rep_index,
                        "timestamp": self._timestamp,
                        "score": rep_score,
                        "lowest_angle": round(deepest.primary_angle or 0.0, 1),
                        "metrics": self._rounded_metrics(deepest.metrics),
                        "tips": list(rep_tips),
                    }
                )
                self.phase = "up"
                self._deepest = None
                self._rep_findings = {}
                rep_completed = True

        if self.phase == "down" and not rep_completed:
            self._track_rep(measurement)

        if rep_completed:
            tips = self.rep_history[-1]["tips"]
            score = rep_score or 0
        else:
            tips = [item.message for item in measurement.findings]
            score = self._live_score(measurement)

        return self._result(
            reason="",
            tips=tips,
            issues=[item.code for item in measurement.findings],
            metrics=measurement.metrics,
            ready=True,
            score=score,
            rep_completed=rep_completed,
            rep_score=rep_score,
            rep_index=rep_index,
        )

    def _start_rep(self, measurement: MovementMeasurement) -> None:
        self._deepest = measurement
        self._rep_findings = {item.code: item for item in measurement.findings}

    def _track_rep(self, measurement: MovementMeasurement) -> None:
        if (
            self._deepest is None
            or measurement.primary_angle is not None
            and self._deepest.primary_angle is not None
            and measurement.primary_angle < self._deepest.primary_angle
        ):
            self._deepest = measurement
            # A repetition is evaluated at its deepest point. This prevents a
            # transient "too shallow" warning during descent from being kept
            # after the user subsequently reaches the target depth.
            self._rep_findings = {
                finding.code: finding for finding in measurement.findings
            }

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
