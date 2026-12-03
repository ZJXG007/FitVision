import cv2
import mediapipe as mp

pose = mp.solutions.pose


class PoseDetector:
    def __enter__(self):
        self.model = pose.Pose(model_complexity=1, min_detection_confidence=0.5,
                               min_tracking_confidence=0.5)
        return self

    def __exit__(self, *exc):
        self.model.close()

    def detect(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        return self.model.process(rgb).pose_landmarks
