"""Training lifecycle independent of camera, analyzer, and WebSocket implementations."""
import uuid
from copy import deepcopy


class TrainingSession:
    def __init__(self, user_id, exercise, analyzer_factory, frame_factory, save, send):
        if exercise not in {"squat", "pushup", "lunge"}:
            raise ValueError("不支持的动作类型")
        self.training_id = str(uuid.uuid4())
        self.user_id = user_id
        self.exercise = exercise
        self.analyzer = analyzer_factory(exercise)  # 每组新实例，计数从零开始
        self.frames = frame_factory()
        self.save = save
        self.send = send
        self.state = "running"
        self.started_at = None
        self.ended_at = None
        self.saved = None
        self.pending_payload = None

    def next_frame(self):
        if self.state != "running":
            return None
        frame, pose = next(self.frames)
        analysis = self.analyzer.analyze(pose)
        if self.started_at is None:
            self.started_at = pose["timestamp"]
        self.ended_at = pose["timestamp"]
        message = {
            "type": "training_update", "training_id": self.training_id,
            "frame_id": analysis["frame_id"], "timestamp": analysis["timestamp"],
            "pose": pose, "analysis": analysis,
        }
        self.send(frame, message)
        return message

    def pause(self):
        if self.state != "running":
            raise ValueError("当前训练无法暂停")
        self.analyzer.pause()
        self.state = "paused"

    def resume(self):
        if self.state != "paused":
            raise ValueError("当前训练无法恢复")
        self.analyzer.resume()
        self.state = "running"

    def end(self):
        if self.saved is not None:
            return self.saved
        if self.pending_payload is None:
            if self.state not in {"running", "paused"}:
                raise ValueError("训练已结束")
            if self.started_at is None:
                raise ValueError("尚无有效训练帧，无法保存")
            self.frames.close()
            self.state = "save_pending"
            self.pending_payload = self.analyzer.build_session_payload(
                training_id=self.training_id, user_id=self.user_id,
                started_at=self.started_at, ended_at=self.ended_at,
            )
        self.saved = self.save(deepcopy(self.pending_payload))
        self.state = "ended"
        return self.saved

    def disconnect(self):
        if self.state in {"running", "paused"}:
            self.frames.close()
            self.state = "interrupted"
