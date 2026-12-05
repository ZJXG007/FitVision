"""Small value objects shared by movement state machines."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Finding:
    """A user-facing correction derived from one frame."""

    code: str
    message: str
    penalty: int = 8


@dataclass
class MovementMeasurement:
    """Normalised output of one exercise-specific measurement."""

    ready: bool
    reason: str = ""
    primary_angle: float | None = None
    primary_metric: str = "angle"
    metrics: dict[str, Any] = field(default_factory=dict)
    findings: tuple[Finding, ...] = ()
    quality_score: float = 0.0
    score_components: dict[str, float] = field(default_factory=dict)
