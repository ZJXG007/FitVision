import unittest

from analysis import ExerciseAnalyzer, classify_exercise
from analysis.models import MovementMeasurement
from analysis.movements.pushup import PushupAnalyzer
from tests.helpers import (
    make_lunge_pose,
    make_pushup_pose,
    make_squat_pose,
    set_joint_angle,
)


class MovementTest(unittest.TestCase):
    def run_sequence(self, exercise, builder, angles):
        analyzer = ExerciseAnalyzer(exercise)
        results = [
            analyzer.analyze(builder(angle, timestamp=1_000 + index * 100))
            for index, angle in enumerate(angles)
        ]
        return analyzer, results

    def arm_pushup(self, analyzer, start_timestamp=1_000):
        for index in range(5):
            analyzer.analyze(
                make_pushup_pose(170, timestamp=start_timestamp + index * 50)
            )

    def test_squat_counts_only_full_repetition(self):
        analyzer, results = self.run_sequence(
            "squat",
            make_squat_pose,
            [170, 145, 120, 90, 90, 90, 120, 170, 170, 170],
        )
        self.assertEqual(analyzer.movement.count, 1)
        self.assertTrue(results[-1]["rep_completed"])
        self.assertGreaterEqual(results[-1]["rep_score"], 80)

    def test_partial_squat_is_not_counted(self):
        analyzer, results = self.run_sequence("squat", make_squat_pose, [170, 120, 170])
        self.assertEqual(analyzer.movement.count, 0)
        self.assertFalse(any(result["rep_completed"] for result in results))

    def test_two_frame_shallow_squat_is_counted_for_feedback(self):
        analyzer, results = self.run_sequence(
            "squat",
            make_squat_pose,
            [170, 145, 145, 170, 170, 170],
        )
        self.assertEqual(analyzer.movement.count, 1)
        self.assertTrue(results[-1]["rep_completed"])
        self.assertIn("SQUAT_DEPTH_SHALLOW", analyzer.movement.rep_history[0]["issues"])

    def test_brief_up_spike_does_not_create_duplicate_count(self):
        analyzer, results = self.run_sequence(
            "squat",
            make_squat_pose,
            [170, 90, 90, 160, 90, 90, 170, 170, 170],
        )
        self.assertEqual(analyzer.movement.count, 1)
        self.assertEqual(sum(result["rep_completed"] for result in results), 1)

    def test_rapid_rebound_within_one_point_two_seconds_counts_once(self):
        analyzer, results = self.run_sequence(
            "squat",
            make_squat_pose,
            [
                170, 90, 90, 170, 170, 170,
                90, 90, 170, 170, 170,
            ],
        )
        self.assertEqual(analyzer.movement.count, 1)
        self.assertEqual(sum(result["rep_completed"] for result in results), 1)

    def test_keypoint_dropout_requires_reliable_up_confirmation(self):
        analyzer = ExerciseAnalyzer("squat")
        analyzer.analyze(make_squat_pose(170, timestamp=1_000))
        analyzer.analyze(make_squat_pose(90, timestamp=1_100))
        analyzer.analyze(make_squat_pose(90, timestamp=1_150))
        dropped = make_squat_pose(90, timestamp=1_200)
        dropped["landmarks"]["right_ankle"]["valid"] = False
        dropped_result = analyzer.analyze(dropped)
        self.assertFalse(dropped_result["ready"])
        self.assertEqual(dropped_result["count"], 0)
        analyzer.analyze(make_squat_pose(170, timestamp=1_300))
        analyzer.analyze(make_squat_pose(170, timestamp=1_400))
        completed = analyzer.analyze(make_squat_pose(170, timestamp=1_500))
        self.assertTrue(completed["rep_completed"])
        self.assertEqual(completed["count"], 1)
        record = analyzer.movement.rep_history[0]
        self.assertFalse(record["data_reliable"])
        self.assertEqual(record["valid_depth_frames"], 2)
        self.assertIn("调整取景", " ".join(completed["tips"]))

    def test_reached_depth_does_not_keep_transient_shallow_tip(self):
        analyzer, results = self.run_sequence(
            "squat", make_squat_pose, [170, 105, 90, 90, 90, 170, 170, 170]
        )
        self.assertEqual(analyzer.movement.count, 1)
        self.assertNotIn("深度不足", " ".join(results[-1]["tips"]))
        self.assertIn("动作完成标准", " ".join(results[-1]["tips"]))

    def test_isolated_angle_spike_is_filtered_from_rep_score(self):
        analyzer, results = self.run_sequence(
            "squat", make_squat_pose, [170, 100, 30, 100, 170, 170, 170]
        )
        record = analyzer.movement.rep_history[0]
        self.assertEqual(analyzer.movement.count, 1)
        self.assertGreaterEqual(results[-1]["rep_score"], 90)
        self.assertGreaterEqual(record["lowest_angle"], 90)
        self.assertGreaterEqual(record["filtered_jump_count"], 1)
        self.assertIn("动作完成标准", " ".join(results[-1]["tips"]))

    def test_sustained_overdeep_squat_has_consistent_correction(self):
        analyzer, results = self.run_sequence(
            "squat", make_squat_pose, [170, 100, 70, 65, 70, 170, 170, 170]
        )
        record = analyzer.movement.rep_history[0]
        self.assertEqual(analyzer.movement.count, 1)
        self.assertIn("SQUAT_DEPTH_EXCESSIVE", record["issues"])
        self.assertIn("下蹲过深", " ".join(results[-1]["tips"]))
        self.assertLess(results[-1]["metrics"]["knee_angle"], 85)
        self.assertLess(results[-1]["rep_score"], 90)

    def test_squat_correction_for_forward_lean(self):
        analyzer = ExerciseAnalyzer("squat")
        analyzer.analyze(make_squat_pose(90, torso_lean=45, timestamp=1_000))
        result = analyzer.analyze(make_squat_pose(90, torso_lean=45, timestamp=1_100))
        self.assertEqual(result["phase"], "down")
        self.assertIn("背部前倾明显", " ".join(result["tips"]))

    def test_pushup_counts_and_flags_broken_body_line(self):
        analyzer = ExerciseAnalyzer("pushup")
        self.arm_pushup(analyzer)
        analyzer.analyze(make_pushup_pose(90, alignment=130, timestamp=1_300))
        bottom = analyzer.analyze(make_pushup_pose(90, alignment=130, timestamp=1_350))
        analyzer.analyze(make_pushup_pose(170, timestamp=1_400))
        analyzer.analyze(make_pushup_pose(170, timestamp=1_500))
        completed = analyzer.analyze(make_pushup_pose(170, timestamp=1_600))
        self.assertEqual(bottom["phase"], "down")
        self.assertIn("身体未保持直线", " ".join(bottom["tips"]))
        self.assertTrue(completed["rep_completed"])
        self.assertEqual(completed["count"], 1)

    def test_pushup_setup_posture_is_not_counted_before_reliable_plank(self):
        analyzer = ExerciseAnalyzer("pushup")
        for index in range(7):
            result = analyzer.analyze(
                make_pushup_pose(70, timestamp=1_000 + index * 50)
            )
            self.assertEqual(result["count"], 0)
            self.assertFalse(result["rep_completed"])
        self.arm_pushup(analyzer, start_timestamp=1_400)
        analyzer.analyze(make_pushup_pose(90, timestamp=1_700))
        analyzer.analyze(make_pushup_pose(90, timestamp=1_750))
        analyzer.analyze(make_pushup_pose(170, timestamp=1_800))
        analyzer.analyze(make_pushup_pose(170, timestamp=1_900))
        completed = analyzer.analyze(make_pushup_pose(170, timestamp=2_000))
        self.assertEqual(completed["count"], 1)

    def test_short_pushup_pose_loss_does_not_discard_current_rep(self):
        analyzer = ExerciseAnalyzer("pushup")
        self.arm_pushup(analyzer)
        analyzer.analyze(make_pushup_pose(90, timestamp=1_300))
        analyzer.analyze(make_pushup_pose(90, timestamp=1_350))
        missing = make_pushup_pose(90, timestamp=1_400)
        missing["landmarks"] = {}
        missing_result = analyzer.analyze(missing)
        self.assertFalse(missing_result["ready"])
        analyzer.analyze(make_pushup_pose(170, timestamp=1_500))
        analyzer.analyze(make_pushup_pose(170, timestamp=1_600))
        completed = analyzer.analyze(make_pushup_pose(170, timestamp=1_700))
        self.assertTrue(completed["rep_completed"])
        self.assertEqual(completed["count"], 1)

    def test_long_pushup_pose_loss_cancels_current_rep_and_requires_rearm(self):
        analyzer = ExerciseAnalyzer("pushup")
        self.arm_pushup(analyzer)
        analyzer.analyze(make_pushup_pose(90, timestamp=1_300))
        analyzer.analyze(make_pushup_pose(90, timestamp=1_350))
        missing = make_pushup_pose(90, timestamp=1_400)
        missing["landmarks"] = {}
        analyzer.analyze(missing)
        resumed = analyzer.analyze(make_pushup_pose(170, timestamp=2_000))
        self.assertEqual(resumed["count"], 0)
        self.assertFalse(resumed["rep_completed"])
        self.assertIn("关键点丢失超过500ms", " ".join(resumed["tips"]))
        self.arm_pushup(analyzer, start_timestamp=2_100)
        analyzer.analyze(make_pushup_pose(90, timestamp=2_400))
        analyzer.analyze(make_pushup_pose(90, timestamp=2_450))
        analyzer.analyze(make_pushup_pose(170, timestamp=2_500))
        analyzer.analyze(make_pushup_pose(170, timestamp=2_600))
        completed = analyzer.analyze(make_pushup_pose(170, timestamp=2_700))
        self.assertEqual(completed["count"], 1)

    def test_pushup_uses_one_visible_body_side_as_fallback(self):
        pose = make_pushup_pose(90)
        for name in ("right_shoulder", "right_hip", "right_ankle"):
            pose["landmarks"][name]["valid"] = False
        result = ExerciseAnalyzer("pushup").analyze(pose)
        self.assertTrue(result["ready"])
        self.assertIsNotNone(result["metrics"]["body_alignment_angle"])

    def test_pushup_uses_more_reliable_arm_for_counting(self):
        pose = make_pushup_pose(90)
        set_joint_angle(
            pose,
            "left_shoulder",
            "left_elbow",
            "left_wrist",
            160,
            0.40,
            0.62,
        )
        for joint in ("shoulder", "elbow", "wrist"):
            pose["landmarks"][f"left_{joint}"]["visibility"] = 0.98
            pose["landmarks"][f"right_{joint}"]["visibility"] = 0.61
        result = ExerciseAnalyzer("pushup").analyze(pose)
        self.assertEqual(result["metrics"]["reliable_arm"], "left")
        self.assertGreater(result["metrics"]["elbow_angle"], 150)

    def test_pushup_shoulder_drop_relaxes_entry_and_recovery_thresholds(self):
        analyzer = PushupAnalyzer()
        standing = MovementMeasurement(
            ready=True,
            primary_angle=160,
            primary_metric="elbow_angle",
            metrics={"shoulder_height": 0.10},
        )
        self.assertFalse(analyzer._can_enter_down(standing))

        shallow_drop = MovementMeasurement(
            ready=True,
            primary_angle=110,
            primary_metric="elbow_angle",
            metrics={"shoulder_height": 0.08},
        )
        self.assertTrue(analyzer._can_enter_down(shallow_drop))

        recovered = MovementMeasurement(
            ready=True,
            primary_angle=147,
            primary_metric="elbow_angle",
            metrics={"shoulder_height": 0.05},
        )
        self.assertTrue(analyzer._can_return_up(recovered))

    def test_pushup_metrics_include_height_and_arm_quality(self):
        result = ExerciseAnalyzer("pushup").analyze(make_pushup_pose(170))
        for key in ("shoulder_height", "shoulder_height_ratio", "reliable_arm", "arm_confidence"):
            self.assertIn(key, result["metrics"])

    def test_lunge_requires_both_legs_to_return_up(self):
        analyzer = ExerciseAnalyzer("lunge")
        analyzer.analyze(make_lunge_pose(170, 170, timestamp=1_000))
        analyzer.analyze(make_lunge_pose(90, 95, timestamp=1_100))
        analyzer.analyze(make_lunge_pose(90, 95, timestamp=1_150))
        unfinished = analyzer.analyze(make_lunge_pose(170, 120, timestamp=1_200))
        analyzer.analyze(make_lunge_pose(170, 170, timestamp=1_300))
        analyzer.analyze(make_lunge_pose(170, 170, timestamp=1_400))
        completed = analyzer.analyze(make_lunge_pose(170, 170, timestamp=1_500))
        self.assertEqual(unfinished["count"], 0)
        self.assertEqual(completed["count"], 1)
        self.assertTrue(completed["rep_completed"])

    def test_classifier_distinguishes_three_synthetic_poses(self):
        self.assertEqual(classify_exercise(make_pushup_pose(90))["exercise"], "pushup")
        self.assertEqual(classify_exercise(make_squat_pose(90))["exercise"], "squat")
        self.assertEqual(classify_exercise(make_lunge_pose(90, 165))["exercise"], "lunge")


if __name__ == "__main__":
    unittest.main()
