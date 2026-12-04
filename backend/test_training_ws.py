import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from backend.app import create_app
from backend.training_ws import handle_training_socket


class Socket:
    def __init__(self):
        self.commands = iter([
            '{"type":"start","user_id":1,"exercise":"squat"}',
            TimeoutError(), '{"type":"pause"}', '{"type":"resume"}',
            TimeoutError(), '{"type":"end"}',
        ])
        self.messages = []

    def receive(self, timeout=None):
        item = next(self.commands)
        if isinstance(item, Exception):
            raise item
        return item

    def send(self, value):
        self.messages.append(json.loads(value))


class Frames:
    def __init__(self):
        self.index = 0
        self.closed = False

    def __next__(self):
        self.index += 1
        return b"jpeg", {"timestamp": self.index, "landmarks": {"left_shoulder": {"x": 0.4, "y": 0.3, "z": -0.1, "visibility": 0.98, "valid": True}}}

    def close(self):
        self.closed = True


class Analyzer:
    def __init__(self, exercise):
        self.exercise = exercise
        self.count = 0

    def analyze(self, pose):
        self.count += 1
        return {"exercise": self.exercise, "frame_id": self.count, "timestamp": pose["timestamp"], "count": self.count}

    def pause(self):
        pass

    def resume(self):
        pass

    def build_session_payload(self, **kwargs):
        return {**kwargs, "exercise": self.exercise, "reps": self.count, "score": 80, "tips": []}

    def build_report(self, training_id, user_id, *, started_at, ended_at):
        return {**self.build_session_payload(training_id=training_id, user_id=user_id,
                                             started_at=started_at, ended_at=ended_at),
                "rep_scores": [80] * self.count, "reps_detail": [{"score": 80}] * self.count}


class TrainingWebSocketTest(unittest.TestCase):
    def test_optional_capture_has_full_updates_report_and_saved_session(self):
        with tempfile.TemporaryDirectory() as directory:
            app = create_app(Path(directory) / "test.db")
            app.test_client().post("/api/users", json={"name": "测试"})
            socket = Socket()
            capture_dir = Path(directory) / "capture"
            with patch.dict("os.environ", {"FITVISION_CAPTURE_DIR": str(capture_dir)}):
                handle_training_socket(socket, app, Analyzer, Frames, lambda frame: frame)
            ended = next(m for m in socket.messages if m["type"] == "training_ended")
            training_id = ended["training_id"]
            updates = [json.loads(line) for line in (capture_dir / f"{training_id}-updates.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual([m["frame_id"] for m in updates], [1, 2, 3, 4])
            self.assertTrue(all("pose" in m and "analysis" in m and "image_jpeg_base64" not in m for m in updates))
            report = json.loads((capture_dir / f"{training_id}-report.json").read_text(encoding="utf-8"))
            self.assertEqual(report["rep_scores"], [80] * 4)
            self.assertEqual(len(report["reps_detail"]), 4)
            self.assertEqual(json.loads((capture_dir / f"{training_id}-training-ended.json").read_text(encoding="utf-8")), ended)
            self.assertEqual(json.loads((capture_dir / f"{training_id}-session.json").read_text(encoding="utf-8")), ended["session"])

    def test_control_frames_and_single_history_record(self):
        with tempfile.TemporaryDirectory() as directory:
            app = create_app(Path(directory) / "test.db")
            app.test_client().post("/api/users", json={"name": "测试"})
            socket = Socket()
            frames = Frames()
            handle_training_socket(socket, app, Analyzer, lambda: frames, lambda frame: frame)
            updates = [m for m in socket.messages if m["type"] == "training_update"]
            ended = [m for m in socket.messages if m["type"] == "training_ended"]
            self.assertEqual(len(updates), 4)
            self.assertEqual(updates[0]["frame_id"], updates[0]["analysis"]["frame_id"])
            self.assertEqual(updates[0]["image_jpeg_base64"], "anBlZw==")
            self.assertTrue(updates[0]["pose"]["landmarks"]["left_shoulder"]["valid"])
            self.assertEqual(updates[0]["analysis"]["count"], 1)
            paused_index = next(i for i, m in enumerate(socket.messages) if m.get("state") == "paused")
            resumed_index = next(i for i, m in enumerate(socket.messages) if i > paused_index and m.get("state") == "running")
            self.assertFalse(any(m["type"] == "training_update" for m in socket.messages[paused_index + 1:resumed_index]))
            self.assertEqual(len(ended), 1)
            self.assertEqual(ended[0]["session"]["reps"], 4)
            history = app.test_client().get("/api/sessions?user_id=1").json
            self.assertEqual(len(history), 1)
            self.assertEqual(history[0]["id"], ended[0]["session"]["id"])
            self.assertEqual(app.test_client().get(f"/api/sessions/{ended[0]['session']['id']}").json["reps"], 4)
            self.assertTrue(frames.closed)


if __name__ == "__main__":
    unittest.main()
