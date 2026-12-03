"""Reusable score curves and score normalisation."""

from __future__ import annotations


def clamp_score(value: float) -> int:
    return int(round(max(0.0, min(100.0, value))))


def score_in_range(
    value: float | None,
    ideal_min: float,
    ideal_max: float,
    tolerance: float,
) -> float:
    """Return 100 inside the ideal range and fall linearly outside it."""

    if value is None:
        return 0.0
    if tolerance <= 0:
        raise ValueError("tolerance must be positive")
    if ideal_min <= value <= ideal_max:
        return 100.0
    distance = ideal_min - value if value < ideal_min else value - ideal_max
    return max(0.0, 100.0 - distance / tolerance * 100.0)


def score_low_is_better(
    value: float | None,
    ideal_max: float,
    tolerance: float,
) -> float:
    """Score a metric for which a smaller value is better."""

    return score_in_range(value, 0.0, ideal_max, tolerance)


def weighted_score(**components: tuple[float, float]) -> float:
    """Combine named ``(score, weight)`` components."""

    total_weight = sum(weight for _score, weight in components.values())
    if total_weight <= 0:
        return 0.0
    return sum(score * weight for score, weight in components.values()) / total_weight
