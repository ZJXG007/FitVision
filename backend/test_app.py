import tempfile
import unittest
from pathlib import Path

try:
    from backend.app import create_app
except ModuleNotFoundError:
    from backend_app import create_app


class BackendApiTest(unittest.TestCase):
    def test_finished_training_is_saved_once_and_visible_in_history(self):
        with tempfile.TemporaryDirectory() as directory:
            app = create_app(Path(directory) / "test.db")
            client = app.test_client()
            user = client.post("/api/users", json={"name": "测试用户"})
            self.assertEqual(user.status_code, 201)
            user_id = user.json["id"]
            record = {
                "training_id": "run-001", "user_id": user_id,
                "exercise": "squat", "started_at": 1000,
                "ended_at": 2000, "reps": 5, "score": 85,
                "tips": ["保持背部挺直"],
            }
            first = client.post("/api/sessions", json=record)
            retry = client.post("/api/sessions", json=record)
            history = client.get(f"/api/sessions?user_id={user_id}")
            self.assertEqual(first.status_code, 201)
            self.assertEqual(retry.status_code, 200)
            self.assertEqual(first.json["id"], retry.json["id"])
            self.assertEqual(len(history.json), 1)
            self.assertEqual(history.json[0]["reps"], 5)
            self.assertEqual(history.json[0]["tips"], ["保持背部挺直"])


if __name__ == "__main__":
    unittest.main()
