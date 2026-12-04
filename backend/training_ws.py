"""WebSocket training protocol. One socket owns one camera and analyzer."""
import base64
import json
import os
from pathlib import Path

from .training_session import TrainingSession


def default_analyzer(exercise):
    from analysis import ExerciseAnalyzer
    return ExerciseAnalyzer(exercise)


def default_frames():
    from vision.main import pose_frames
    return pose_frames(camera_index=0)


def default_encode(frame):
    import cv2
    ok, encoded = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
    if not ok:
        raise ValueError("画面 JPEG 编码失败")
    return encoded.tobytes()


def handle_training_socket(ws, app, analyzer_factory=None, frame_factory=None, encode_frame=None):
    analyzer_factory = analyzer_factory or default_analyzer
    frame_factory = frame_factory or default_frames
    encode_frame = encode_frame or default_encode
    session = None
    capture = None
    capture_path = os.environ.get("FITVISION_CAPTURE_DIR")

    def send(message):
        ws.send(json.dumps(message, ensure_ascii=False, allow_nan=False))

    def send_frame(frame, message):
        # JPEG and pose share training_id/frame_id/timestamp in one message.
        if capture is not None:
            capture.write(json.dumps(message, ensure_ascii=False, allow_nan=False) + "\n")
            capture.flush()
        message["image_jpeg_base64"] = base64.b64encode(encode_frame(frame)).decode("ascii")
        send(message)

    def save(payload):
        response = app.test_client().post("/api/sessions", json=payload)
        if response.status_code not in (200, 201):
            raise ValueError(response.json.get("error", {}).get("message", "保存失败"))
        return response.json

    try:
        while True:
            try:
                raw = ws.receive(timeout=0.01 if session and session.state == "running" else None)
            except TimeoutError:
                raw = None
            except Exception as error:
                # A disconnected browser cannot receive an error message.
                if error.__class__.__name__ == "ConnectionClosed":
                    break
                raise

            if raw is not None:
                try:
                    command = json.loads(raw)
                    if not isinstance(command, dict):
                        raise ValueError("消息必须是 JSON 对象")
                    kind = command.get("type")
                    if kind == "start":
                        if session is not None:
                            raise ValueError("此连接已经开始训练")
                        user_id = command.get("user_id")
                        if type(user_id) is not int or user_id < 1:
                            raise ValueError("user_id 必须是正整数")
                        if app.test_client().get(f"/api/users/{user_id}").status_code != 200:
                            raise ValueError("用户不存在")
                        session = TrainingSession(user_id, command.get("exercise"), analyzer_factory, frame_factory, save, send_frame)
                        if capture_path:
                            folder = Path(capture_path)
                            folder.mkdir(parents=True, exist_ok=True)
                            capture = (folder / f"{session.training_id}-updates.jsonl").open("w", encoding="utf-8")
                        send({"type": "state", "state": "running", "training_id": session.training_id})
                    elif kind == "pause" and session:
                        session.pause()
                        send({"type": "state", "state": "paused", "training_id": session.training_id})
                    elif kind == "resume" and session:
                        session.resume()
                        send({"type": "state", "state": "running", "training_id": session.training_id})
                    elif kind == "end" and session:
                        saved = session.end()
                        ended = {"type": "training_ended", "training_id": session.training_id, "session": saved}
                        if capture_path:
                            folder = Path(capture_path)
                            report = session.analyzer.build_report(
                                session.training_id, session.user_id,
                                started_at=session.started_at, ended_at=session.ended_at,
                            )
                            for name, data in (("report", report), ("training-ended", ended), ("session", saved)):
                                (folder / f"{session.training_id}-{name}.json").write_text(
                                    json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2), encoding="utf-8"
                                )
                        send(ended)
                        break
                    else:
                        raise ValueError("无效的训练控制消息")
                except (ValueError, TypeError, KeyError, ImportError) as error:
                    send({"type": "error", "code": "TRAINING_ERROR", "message": str(error)})

            if session and session.state == "running":
                try:
                    session.next_frame()
                except StopIteration:
                    send({"type": "error", "code": "CAMERA_ENDED", "message": "摄像头画面已结束"})
                    break
                except (ValueError, TypeError, KeyError, ImportError) as error:
                    send({"type": "error", "code": "TRAINING_ERROR", "message": str(error)})
                    break
    finally:
        if capture is not None:
            capture.close()
        if session:
            session.disconnect()
