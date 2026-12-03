"""FitVision C module: Flask REST API and SQLite persistence."""
import os
import sqlite3
from pathlib import Path

from flask import Flask, g, jsonify, request
from flask_sock import Sock


SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, age INTEGER,
 height_cm REAL, weight_kg REAL
);
CREATE TABLE IF NOT EXISTS plans (
 id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
 exercise TEXT NOT NULL, target_reps INTEGER NOT NULL, target_score REAL
);
CREATE TABLE IF NOT EXISTS sessions (
 id INTEGER PRIMARY KEY, training_id TEXT NOT NULL UNIQUE,
 user_id INTEGER NOT NULL REFERENCES users(id),
 exercise TEXT NOT NULL, started_at INTEGER NOT NULL, ended_at INTEGER NOT NULL,
 reps INTEGER NOT NULL, score REAL, tips TEXT NOT NULL DEFAULT '[]'
);
"""
EXERCISES = {"squat", "pushup", "lunge"}


def create_app(database=None):
    app = Flask(__name__)
    app.config["DATABASE"] = str(database or os.environ.get("FITVISION_DB") or Path(__file__).with_name("fitvision.db"))

    @app.after_request
    def allow_local_frontend(response):
        origin = request.headers.get("Origin")
        if origin in {"http://localhost:5173", "http://127.0.0.1:5173"} and request.path.startswith("/api/"):
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Vary"] = "Origin"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type"
        return response

    def db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON")
        return g.db

    @app.teardown_appcontext
    def close_db(_error):
        connection = g.pop("db", None)
        if connection is not None:
            connection.close()

    with app.app_context():
        db().executescript(SCHEMA)
        db().commit()

    def fail(message, status=400):
        return jsonify(error={"code": "VALIDATION_ERROR" if status == 400 else "NOT_FOUND", "message": message}), status

    @app.errorhandler(sqlite3.IntegrityError)
    def integrity_error(_error):
        return jsonify(error={"code": "CONFLICT", "message": "数据约束冲突"}), 409

    @app.errorhandler(sqlite3.Error)
    def database_error(_error):
        return jsonify(error={"code": "DATABASE_ERROR", "message": "数据库操作失败"}), 500

    def positive_int(value):
        return type(value) is int and value > 0

    def optional_number(value, low=0, high=None):
        return value is None or (type(value) in (int, float) and low <= value and (high is None or value <= high))

    def valid_user(data):
        return ("name" not in data or isinstance(data["name"], str) and bool(data["name"].strip())) and ("age" not in data or data["age"] is None or type(data["age"]) is int and 1 <= data["age"] <= 120) and all(optional_number(data.get(k)) for k in ("height_cm", "weight_kg"))

    def valid_plan(data):
        return ("exercise" not in data or data["exercise"] in EXERCISES) and ("target_reps" not in data or positive_int(data["target_reps"])) and optional_number(data.get("target_score"), 0, 100)

    def payload(required):
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or any(key not in data for key in required):
            return None
        return data

    def insert(table, fields, data):
        names = ", ".join(fields)
        marks = ", ".join("?" for _ in fields)
        cursor = db().execute(f"INSERT INTO {table} ({names}) VALUES ({marks})", [data.get(k) for k in fields])
        db().commit()
        return cursor.lastrowid

    def get(table, item_id):
        row = db().execute(f"SELECT * FROM {table} WHERE id = ?", (item_id,)).fetchone()
        return dict(row) if row else None

    def update(table, item_id, allowed):
        data = payload(())
        if data is None or not data or set(data) - set(allowed):
            return fail("请求字段无效")
        if table == "users" and not valid_user(data) or table == "plans" and not valid_plan(data):
            return fail("请求字段值无效")
        if get(table, item_id) is None:
            return fail("记录不存在", 404)
        fields = list(data)
        db().execute(f"UPDATE {table} SET {', '.join(k + ' = ?' for k in fields)} WHERE id = ?", [data[k] for k in fields] + [item_id])
        db().commit()
        return jsonify(get(table, item_id))

    @app.post("/api/users")
    def create_user():
        data = payload(("name",))
        if data is None or not valid_user(data):
            return fail("name 必须为非空字符串")
        item_id = insert("users", ("name", "age", "height_cm", "weight_kg"), data)
        return jsonify(get("users", item_id)), 201

    @app.get("/api/users/<int:item_id>")
    def read_user(item_id):
        item = get("users", item_id)
        return jsonify(item) if item else fail("用户不存在", 404)

    @app.put("/api/users/<int:item_id>")
    def edit_user(item_id):
        return update("users", item_id, ("name", "age", "height_cm", "weight_kg"))

    @app.post("/api/plans")
    def create_plan():
        data = payload(("user_id", "exercise", "target_reps"))
        if data is None or not positive_int(data["user_id"]) or not valid_plan(data):
            return fail("计划参数无效")
        if get("users", data["user_id"]) is None:
            return fail("用户不存在", 404)
        item_id = insert("plans", ("user_id", "exercise", "target_reps", "target_score"), data)
        return jsonify(get("plans", item_id)), 201

    @app.get("/api/plans")
    def list_plans():
        user_id = request.args.get("user_id", type=int)
        if user_id is None:
            return fail("需要 user_id")
        return jsonify([dict(row) for row in db().execute("SELECT * FROM plans WHERE user_id = ? ORDER BY id DESC", (user_id,))])

    @app.put("/api/plans/<int:item_id>")
    def edit_plan(item_id):
        return update("plans", item_id, ("exercise", "target_reps", "target_score"))

    @app.delete("/api/plans/<int:item_id>")
    def delete_plan(item_id):
        if get("plans", item_id) is None:
            return fail("计划不存在", 404)
        db().execute("DELETE FROM plans WHERE id = ?", (item_id,))
        db().commit()
        return "", 204

    @app.post("/api/sessions")
    def create_session():
        import json
        data = payload(("training_id", "user_id", "exercise", "started_at", "ended_at", "reps"))
        if data is None or not isinstance(data["training_id"], str) or not data["training_id"] or not positive_int(data["user_id"]) or data["exercise"] not in EXERCISES or type(data["reps"]) is not int or data["reps"] < 0 or not all(type(data[k]) is int for k in ("started_at", "ended_at")) or data["ended_at"] < data["started_at"] or not optional_number(data.get("score"), 0, 100) or not isinstance(data.get("tips", []), list) or not all(isinstance(tip, str) for tip in data.get("tips", [])):
            return fail("训练记录参数无效")
        if get("users", data["user_id"]) is None:
            return fail("用户不存在", 404)
        existing = db().execute("SELECT id FROM sessions WHERE training_id = ?", (data["training_id"],)).fetchone()
        if existing:
            old = session(existing["id"])
            if any(old[key] != data.get(key) for key in ("user_id", "exercise", "started_at", "ended_at", "reps", "score")) or old["tips"] != data.get("tips", []):
                return jsonify(error={"code": "CONFLICT", "message": "training_id 已用于其他训练数据"}), 409
            return jsonify(old), 200
        data["tips"] = json.dumps(data.get("tips", []), ensure_ascii=False)
        item_id = insert("sessions", ("training_id", "user_id", "exercise", "started_at", "ended_at", "reps", "score", "tips"), data)
        return jsonify(session(item_id)), 201

    def session(item_id):
        import json
        item = get("sessions", item_id)
        if item:
            item["tips"] = json.loads(item["tips"])
        return item

    @app.get("/api/sessions")
    def list_sessions():
        user_id = request.args.get("user_id", type=int)
        if user_id is None:
            return fail("需要 user_id")
        rows = db().execute("SELECT id FROM sessions WHERE user_id = ? ORDER BY started_at DESC", (user_id,))
        return jsonify([session(row["id"]) for row in rows])

    @app.get("/api/sessions/<int:item_id>")
    def read_session(item_id):
        item = session(item_id)
        return jsonify(item) if item else fail("记录不存在", 404)

    @app.delete("/api/sessions/<int:item_id>")
    def delete_session(item_id):
        if get("sessions", item_id) is None:
            return fail("记录不存在", 404)
        db().execute("DELETE FROM sessions WHERE id = ?", (item_id,))
        db().commit()
        return "", 204

    sock = Sock(app)

    @sock.route("/ws/training")
    def training_socket(ws):
        from backend.training_ws import handle_training_socket
        handle_training_socket(ws, app)

    return app


if __name__ == "__main__":
    create_app().run()
