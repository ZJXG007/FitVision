"""Run the FitVision B camera demonstration with member A's pose generator."""

from __future__ import annotations

import argparse
import json
import time
import uuid

from analysis import EXERCISES, ExerciseAnalyzer

OVERLAY_TIPS = {
    "POSE_NOT_READY": "Move joints into view",
    "SQUAT_DEPTH_SHALLOW": "Squat a little deeper",
    "SQUAT_ASYMMETRY": "Keep both legs balanced",
    "SQUAT_BACK_LEAN": "Chest up, keep back neutral",
    "SQUAT_BACK_LEAN_MILD": "Brace your core",
    "SQUAT_KNEE_VALGUS": "Track knees over toes",
    "PUSHUP_DEPTH_SHALLOW": "Lower your chest more",
    "PUSHUP_BODY_NOT_STRAIGHT": "Brace core, keep body straight",
    "PUSHUP_ARM_ASYMMETRY": "Keep elbows symmetrical",
    "LUNGE_DEPTH_SHALLOW": "Lower into the lunge",
    "LUNGE_TORSO_LEAN": "Keep your torso upright",
    "LUNGE_KNEE_FORWARD": "Keep the front shin vertical",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="FitVision exercise analysis camera demo")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--exercise", choices=sorted(EXERCISES), default="squat")
    parser.add_argument("--user-id", type=int, default=1)
    parser.add_argument("--training-id", default=f"run-{uuid.uuid4().hex[:8]}")
    parser.add_argument("--json", action="store_true", help="print one analysis JSON per frame")
    args = parser.parse_args()

    try:
        import cv2
        from vision.main import pose_frames
        from vision.skeleton_drawer import draw_skeleton
    except ModuleNotFoundError as error:
        parser.exit(
            2,
            "Missing integration dependency. Install A's requirements and put "
            "B's analysis folder beside A's vision folder.\n"
            f"Details: {error}\n",
        )

    analyzer = ExerciseAnalyzer(args.exercise)
    frames = pose_frames(args.camera)
    started_at = time.time_ns() // 1_000_000
    window = "FitVision B - Q or Esc to quit"
    try:
        for frame, pose in frames:
            result = analyzer.analyze(pose)
            draw_skeleton(frame, pose)
            cv2.putText(
                frame,
                f"{result['exercise'].upper()}  {result['phase']}  Repeats: {result['count']}",
                (16, 32),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.75,
                (60, 220, 120),
                2,
            )
            cv2.putText(
                frame,
                f"Score: {result['score']}  Frames: {result['frame_id']}",
                (16, 64),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (235, 220, 80),
                2,
            )
            if result["tips"]:
                overlay_tip = OVERLAY_TIPS.get(
                    result["issues"][0] if result["issues"] else "",
                    "Good form",
                )
                cv2.putText(
                    frame,
                    overlay_tip,
                    (16, 96),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.58,
                    (70, 160, 255),
                    2,
                )
            cv2.imshow(window, frame)
            if args.json:
                print(json.dumps(result, ensure_ascii=False), flush=True)
            if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                break
            if cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                break
    except (RuntimeError, cv2.error) as error:
        parser.exit(1, f"FitVision demo stopped: {error}\n")
    finally:
        frames.close()
        cv2.destroyAllWindows()
        ended_at = time.time_ns() // 1_000_000
        try:
            report = analyzer.build_report(
                args.training_id,
                args.user_id,
                started_at=started_at,
                ended_at=ended_at,
            )
        except ValueError:
            report = {}
        print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
