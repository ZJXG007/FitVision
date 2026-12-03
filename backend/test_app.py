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
            self.assertEqual(client.post("/api/sessions", json={**record, "reps": 6}).status_code, 409)
            self.assertEqual(client.post("/api/plans", json={"user_id": user_id, "exercise": "squat", "target_reps": 10}).status_code, 201)
            self.assertEqual(len(client.get(f"/api/plans?user_id={user_id}").json), 1)
            self.assertEqual(client.delete(f"/api/sessions/{first.json['id']}").status_code, 204)
            self.assertEqual(client.get(f"/api/sessions?user_id={user_id}").json, [])

    def test_validation_returns_json_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            client = create_app(Path(directory) / "test.db").test_client()
            self.assertEqual(client.post("/api/users", json={"name": ""}).status_code, 400)
            self.assertEqual(client.post("/api/users", json={"name": "甲", "age": -2}).status_code, 400)
            self.assertEqual(client.post("/api/plans", json={"user_id": 999, "exercise": "squat", "target_reps": 2}).status_code, 404)
            self.assertEqual(client.get("/api/sessions?user_id=x").json["error"]["code"], "VALIDATION_ERROR")

    def test_vite_dev_server_can_call_rest_api(self):
        with tempfile.TemporaryDirectory() as directory:
            client = create_app(Path(directory) / "test.db").test_client()
            headers = {"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"}
            preflight = client.options("/api/users", headers=headers)
            self.assertEqual(preflight.status_code, 200)
            self.assertEqual(preflight.headers["Access-Control-Allow-Origin"], "http://localhost:5173")
            self.assertIn("Content-Type", preflight.headers["Access-Control-Allow-Headers"])
            response = client.post("/api/users", json={"name": "前端用户"}, headers={"Origin": "http://localhost:5173"})
            self.assertEqual(response.status_code, 201)
            self.assertEqual(response.headers["Access-Control-Allow-Origin"], "http://localhost:5173")


if __name__ == "__main__":
    unittest.main()
