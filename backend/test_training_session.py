import unittest

try:
    from backend.training_session import TrainingSession
except ModuleNotFoundError:
    from training_session import TrainingSession


class Frames:
    def __init__(self):
        self.closed = False
        self.index = 0

    def __next__(self):
        self.index += 1
        return b"frame", {"timestamp": self.index}

    def close(self):
        self.closed = True


class Analyzer:
    def __init__(self, exercise):
        self.exercise = exercise
        self.count = 0
        self.paused = False

    def analyze(self, pose):
        self.count += 1
        return {"frame_id": self.count, "timestamp": pose["timestamp"], "count": self.count}

    def pause(self):
        self.paused = True

    def resume(self):
        self.paused = False

    def build_session_payload(self, **kwargs):
        return {**kwargs, "exercise": self.exercise, "reps": self.count}


class TrainingSessionTest(unittest.TestCase):
    def test_lifecycle_and_single_save(self):
        saved, sent = [], []
        session = TrainingSession(1, "squat", Analyzer, Frames, lambda p: saved.append(p) or {"id": 7}, lambda f, m: sent.append(m))
        message = session.next_frame()
        self.assertEqual(message["frame_id"], message["analysis"]["frame_id"])
        self.assertEqual(message["timestamp"], message["pose"]["timestamp"])
        session.pause()
        self.assertIsNone(session.next_frame())
        session.resume()
        session.next_frame()
        self.assertEqual(session.end(), {"id": 7})
        self.assertEqual(session.end(), {"id": 7})
        self.assertEqual(len(saved), 1)
        self.assertTrue(session.frames.closed)

    def test_disconnect_releases_camera_without_saving(self):
        saved = []
        session = TrainingSession(1, "squat", Analyzer, Frames, saved.append, lambda f, m: None)
        session.disconnect()
        self.assertTrue(session.frames.closed)
        self.assertEqual(saved, [])


if __name__ == "__main__":
    unittest.main()
