import math
import unittest

import numpy as np

from analysis.angles import (
    angle_between_points,
    angle_from_vertical,
    landmark_angle,
    landmark_point,
)
from tests.helpers import make_squat_pose, pose_shell, set_point


class AngleTest(unittest.TestCase):
    def test_right_angle(self):
        angle = angle_between_points(
            np.array((0.0, 10.0)),
            np.array((10.0, 10.0)),
            np.array((10.0, 0.0)),
        )
        self.assertAlmostEqual(angle, 90.0)

    def test_non_square_frame_uses_pixel_coordinates(self):
        pose = pose_shell()
        pose["frame_width"] = 200
        pose["frame_height"] = 100
        set_point(pose, "left_hip", 0.10, 0.10)
        set_point(pose, "left_knee", 0.30, 0.40)
        set_point(pose, "left_ankle", 0.70, 0.20)
        first = landmark_point(pose, "left_hip")
        vertex = landmark_point(pose, "left_knee")
        third = landmark_point(pose, "left_ankle")
        expected = math.degrees(
            math.acos(
                np.dot(first - vertex, third - vertex)
                / (np.linalg.norm(first - vertex) * np.linalg.norm(third - vertex))
            )
        )
        self.assertAlmostEqual(landmark_angle(pose, "left_hip", "left_knee", "left_ankle"), expected)

    def test_invalid_landmark_returns_none(self):
        pose = make_squat_pose(90)
        pose["landmarks"]["left_ankle"]["valid"] = False
        self.assertIsNone(landmark_angle(pose, "left_hip", "left_knee", "left_ankle"))

    def test_upright_lean_is_zero(self):
        self.assertAlmostEqual(
            angle_from_vertical(np.array((0.5, 0.2)), np.array((0.5, 0.8))),
            0.0,
        )


if __name__ == "__main__":
    unittest.main()
