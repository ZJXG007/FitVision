import math

from .pose_detector import pose

REQUIRED = {"nose"} | {
    f"{side}_{joint}"
    for side in ("left", "right")
    for joint in ("shoulder", "elbow", "wrist", "hip", "knee", "ankle")
}


class LandmarkProcessor:
    def __init__(self, alpha=0.55, min_visibility=0.5):
        if not 0 < alpha <= 1 or not 0 <= min_visibility <= 1:
            raise ValueError("Invalid smoothing or visibility threshold.")
        self.alpha = alpha
        self.min_visibility = min_visibility
        self.previous = {}

    def process(self, result, timestamp, width, height):
        landmarks = {}
        if result is not None:
            for key, point in zip(pose.PoseLandmark, result.landmark, strict=True):
                name = key.name.lower()
                coords = (point.x, point.y, point.z)
                visibility = point.visibility if math.isfinite(point.visibility) else 0.0
                valid = (all(map(math.isfinite, coords))
                         and 0 <= point.x <= 1 and 0 <= point.y <= 1
                         and visibility >= self.min_visibility)
                if valid and name in self.previous:
                    coords = tuple(self.alpha * current + (1 - self.alpha) * previous
                                   for current, previous in zip(coords, self.previous[name]))
                x, y, z = coords if valid else (None, None, None)
                landmarks[name] = dict(x=x, y=y, z=z, visibility=visibility, valid=valid)
        self.previous = {
            name: (point["x"], point["y"], point["z"])
            for name, point in landmarks.items() if point["valid"]
        }
        return dict(timestamp=timestamp, frame_width=width, frame_height=height,
                    detected=bool(landmarks), body_complete=REQUIRED <= self.previous.keys(),
                    landmarks=landmarks)
