import json
import unittest

from analysis import ExerciseAnalyzer
from tests.helpers import make_squat_pose


class AnalyzerIntegrationTest(unittest.TestCase):
    def test_frame_result_is_strict_json_and_reports_missing_joints(self):
        analyzer = ExerciseAnalyzer("squat")
        pose = make_squat_pose(170, timestamp=1_000)
        for name in (
            "left_hip",
            "right_hip",
            "left_knee",
            "right_knee",
            "left_ankle",
            "right_ankle",
        ):
            pose["landmarks"][name]["valid"] = False
        result = analyzer.analyze(pose)
        json.dumps(result, ensure_ascii=False, allow_nan=False)
        self.assertFalse(result["ready"])
        self.assertEqual(result["count"], 0)
        self.assertEqual(result["issues"], ["POSE_NOT_READY"])

    def test_pause_does_not_count_or_advance_frames(self):
        analyzer = ExerciseAnalyzer("squat")
        analyzer.analyze(make_squat_pose(170, timestamp=1_000))
        analyzer.pause()
        paused = analyzer.analyze(make_squat_pose(90, timestamp=1_100))
        self.assertTrue(paused["paused"])
        self.assertEqual(analyzer.frame_count, 1)
        self.assertEqual(analyzer.movement.count, 0)
        analyzer.resume()
        analyzer.analyze(make_squat_pose(90, timestamp=1_200))
        analyzer.analyze(make_squat_pose(90, timestamp=1_250))
        analyzer.analyze(make_squat_pose(170, timestamp=1_300))
        analyzer.analyze(make_squat_pose(170, timestamp=1_400))
        analyzer.analyze(make_squat_pose(170, timestamp=1_500))
        self.assertEqual(analyzer.movement.count, 1)

    def test_session_payload_matches_c_backend_contract(self):
        analyzer = ExerciseAnalyzer("squat")
        for index, angle in enumerate(
            [170, 145, 120, 90, 90, 90, 120, 170, 170, 170]
        ):
            analyzer.analyze(make_squat_pose(angle, timestamp=1_000 + index * 100))
        payload = analyzer.build_session_payload(
            "run-b-001",
            7,
            started_at=1_000,
            ended_at=1_900,
        )
        self.assertEqual(
            set(payload),
            {
                "training_id",
                "user_id",
                "exercise",
                "started_at",
                "ended_at",
                "reps",
                "score",
                "tips",
            },
        )
        self.assertEqual(payload["exercise"], "squat")
        self.assertEqual(payload["reps"], 1)
        self.assertIsInstance(payload["score"], int)
        self.assertIsInstance(payload["tips"], list)

    def test_report_contains_rep_metrics(self):
        analyzer = ExerciseAnalyzer("squat")
        for index, angle in enumerate([170, 90, 90, 170, 170, 170]):
            analyzer.analyze(make_squat_pose(angle, timestamp=1_000 + index * 100))
        report = analyzer.build_report("run-b-002", 3)
        self.assertEqual(report["duration_ms"], 500)
        self.assertEqual(len(report["reps_detail"]), 1)
        detail = report["reps_detail"][0]
        self.assertIn("knee_angle", detail["metrics"])
        self.assertIsInstance(detail["lowest_frame_id"], int)
        self.assertIsInstance(detail["lowest_timestamp"], int)
        self.assertIn("depth", detail["score_components"])
        self.assertIsInstance(detail["score_penalty"], int)
        self.assertIsInstance(detail["issues"], list)
        self.assertEqual(detail["timestamp"], 1_500)
        self.assertEqual(detail["lowest_timestamp"], 1_100)

    def test_session_tips_use_completed_rep_findings_not_transient_shallow(self):
        analyzer = ExerciseAnalyzer("squat")
        for index, angle in enumerate([170, 105, 70, 65, 70, 170, 170, 170]):
            analyzer.analyze(make_squat_pose(angle, timestamp=1_000 + index * 100))
        payload = analyzer.build_session_payload(
            "run-b-overdeep",
            4,
            started_at=1_000,
            ended_at=1_700,
        )
        joined = " ".join(payload["tips"])
        self.assertIn("下蹲过深", joined)
        self.assertNotIn("深度不足", joined)

    def test_unsupported_exercise_is_rejected(self):
        with self.assertRaises(ValueError):
            ExerciseAnalyzer("burpee")


if __name__ == "__main__":
    unittest.main()
