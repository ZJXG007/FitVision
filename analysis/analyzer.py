"""Public per-frame analyzer and training-session summary builder."""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Mapping
from typing import Any

from .movements import LungeAnalyzer, PushupAnalyzer, SquatAnalyzer

EXERCISES = {
    "squat": SquatAnalyzer,
    "pushup": PushupAnalyzer,
    "lunge": LungeAnalyzer,
}


class ExerciseAnalyzer:
    """Stateful analyzer for one workout set.

    Create one instance when C receives ``start``; call :meth:`reset` when the
    same instance is reused for another training. ``analyze`` accepts exactly
    the pose dictionary returned by A's ``pose_frames`` generator.
    """

    def __init__(self, exercise: str) -> None:
        key = exercise.strip().lower() if isinstance(exercise, str) else ""
        if key not in EXERCISES:
            supported = ", ".join(EXERCISES)
            raise ValueError(f"unsupported exercise {exercise!r}; choose one of: {supported}")
        self.exercise = key
        self.movement = EXERCISES[key]()
        self.reset()

    def reset(self) -> None:
        self.movement.reset()
        self.paused = False
        self.frame_count = 0
        self.valid_frame_count = 0
        self.started_at: int | None = None
        self.last_timestamp: int | None = None
        self._frame_score_total = 0
        self._frame_score_count = 0
        self._tip_counts: Counter[str] = Counter()
        self.last_result: dict[str, Any] = {
            "exercise": self.exercise,
            "phase": "up",
            "count": 0,
            "score": 0,
            "tips": ["等待开始训练"],
            "rep_completed": False,
            "rep_score": None,
            "rep_index": None,
            "ready": False,
            "reason": "等待人体姿态",
            "metrics": {},
            "issues": [],
            "frame_id": 0,
            "timestamp": None,
            "paused": False,
        }

    def pause(self) -> None:
        self.paused = True

    def resume(self) -> None:
        self.paused = False

    def analyze(self, pose: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(pose, Mapping):
            raise TypeError("pose must be the dictionary produced by vision.main.pose_frames")
        if self.paused:
            paused_result = dict(self.last_result)
            paused_result["paused"] = True
            return paused_result

        timestamp = pose.get("timestamp")
        if isinstance(timestamp, bool) or not isinstance(timestamp, (int, float)):
            raise ValueError("pose.timestamp must be a Unix millisecond number")
        timestamp = int(timestamp)

        self.frame_count += 1
        if self.started_at is None:
            self.started_at = timestamp
        self.last_timestamp = timestamp

        result = self.movement.process(pose, frame_id=self.frame_count)
        result["frame_id"] = self.frame_count
        result["timestamp"] = timestamp
        result["paused"] = False
        self.last_result = result

        if result["ready"]:
            self.valid_frame_count += 1
            self._frame_score_total += int(result["score"])
            self._frame_score_count += 1
            for code, message in zip(result["issues"], result["tips"]):
                if code != "POSE_NOT_READY":
                    self._tip_counts[message] += 1
        return result

    def build_session_payload(
        self,
        training_id: str,
        user_id: int,
        *,
        started_at: int | None = None,
        ended_at: int | None = None,
    ) -> dict[str, Any]:
        """Build the exact body accepted by C's ``POST /api/sessions``."""

        if not isinstance(training_id, str) or not training_id.strip():
            raise ValueError("training_id must be a non-empty string")
        if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id < 1:
            raise ValueError("user_id must be a positive integer")

        start = self.started_at if started_at is None else started_at
        end = self.last_timestamp if ended_at is None else ended_at
        if start is None or end is None:
            raise ValueError("no valid timestamp available; pass started_at and ended_at")
        if (
            isinstance(start, bool)
            or isinstance(end, bool)
            or not isinstance(start, int)
            or not isinstance(end, int)
            or end < start
        ):
            raise ValueError("started_at/ended_at must be integer milliseconds and end >= start")

        if self.movement.rep_scores:
            score = math.floor(
                sum(self.movement.rep_scores) / len(self.movement.rep_scores) + 0.5
            )
        elif self._frame_score_count:
            score = math.floor(
                self._frame_score_total / self._frame_score_count + 0.5
            )
        else:
            score = 0

        if self.movement.rep_history:
            rep_tip_counts: Counter[str] = Counter()
            for record in self.movement.rep_history:
                for tip in record["tips"]:
                    if tip != "动作完成标准，继续保持":
                        rep_tip_counts[tip] += 1
            tips = [
                message for message, _count in rep_tip_counts.most_common(3)
            ]
            if not tips:
                tips = ["动作完成稳定，继续保持"]
        else:
            tips = [
                message for message, _count in self._tip_counts.most_common(3)
            ]
            if not tips:
                tips = ["本组未完成有效重复，请调整位置后重试"]

        return {
            "training_id": training_id.strip(),
            "user_id": user_id,
            "exercise": self.exercise,
            "started_at": start,
            "ended_at": end,
            "reps": self.movement.count,
            "score": score,
            "tips": tips,
        }

    def build_report(
        self,
        training_id: str,
        user_id: int,
        *,
        started_at: int | None = None,
        ended_at: int | None = None,
    ) -> dict[str, Any]:
        payload = self.build_session_payload(
            training_id,
            user_id,
            started_at=started_at,
            ended_at=ended_at,
        )
        return {
            **payload,
            "duration_ms": payload["ended_at"] - payload["started_at"],
            "frames": self.frame_count,
            "valid_frames": self.valid_frame_count,
            "rep_scores": list(self.movement.rep_scores),
            "reps_detail": list(self.movement.rep_history),
        }
