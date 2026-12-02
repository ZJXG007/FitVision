import cv2

from .pose_detector import pose


def draw_skeleton(frame, data):
    height, width = frame.shape[:2]
    positions = {}
    for key in pose.PoseLandmark:
        point = data["landmarks"].get(key.name.lower())
        if point is not None and point["valid"]:
            positions[key.value] = (round(point["x"] * (width - 1)),
                                    round(point["y"] * (height - 1)))
    for start, end in pose.POSE_CONNECTIONS:
        if start in positions and end in positions:
            cv2.line(frame, positions[start], positions[end], (80, 220, 120), 2)
    for position in positions.values():
        cv2.circle(frame, position, 4, (30, 160, 255), -1)
