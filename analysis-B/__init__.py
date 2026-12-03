"""FitVision exercise analysis package.

The public entry points are intentionally small:

* ``ExerciseAnalyzer`` consumes one A-module pose packet per frame.
* ``classify_exercise`` provides an optional geometry-based exercise hint.
* The angle helpers can be reused by tests, demos, and visualisation code.
"""

from .analyzer import EXERCISES, ExerciseAnalyzer
from .angles import (
    angle_between_points,
    angle_from_vertical,
    body_alignment_angle,
    horizontal_distance,
    landmark_angle,
    landmark_point,
    pair_midpoint,
)
from .recognizer import classify_exercise

__all__ = [
    "EXERCISES",
    "ExerciseAnalyzer",
    "angle_between_points",
    "angle_from_vertical",
    "body_alignment_angle",
    "classify_exercise",
    "horizontal_distance",
    "landmark_angle",
    "landmark_point",
    "pair_midpoint",
]
