# FitVision 后端运行说明

在仓库根目录运行：

```powershell
python -m pip install -r requirements.txt
python -m backend.app
```

REST API 默认监听 `http://127.0.0.1:5000`；WebSocket 地址为 `ws://127.0.0.1:5000/ws/training`。先创建用户，再发送 `start`。接口消息格式见 `docs/backend-interface.md`。

运行测试：

```powershell
python -m unittest -v backend.test_app backend.test_training_session backend.test_training_ws
```

`analysis/` 已由 B 的 PR #2 合入 `master`。在仓库根目录可运行 `python -c "from analysis import ExerciseAnalyzer; print(ExerciseAnalyzer('squat'))"` 验证导入。真实训练仍需要摄像头和 MediaPipe/OpenCV 依赖。

## 首轮深蹲联调

1. 使用 `frontend-D` 的 `cc67e5f` 或后续提交启动前端，设置 `VITE_APP_MODE=real`、`VITE_API_BASE_URL=http://127.0.0.1:5000/api`、`VITE_WS_URL=ws://127.0.0.1:5000/ws/training`。
2. 前端目前用 `user_id: 1` 发起训练。启动后端后，在另一 PowerShell 运行 `Invoke-RestMethod http://127.0.0.1:5000/api/users/1` 检查用户是否存在。新建的空数据库可用下面的命令创建第一个用户：

   ```powershell
   Invoke-RestMethod -Uri http://127.0.0.1:5000/api/users -Method Post -ContentType 'application/json' -Body '{"name":"FitVision联调用户","age":20,"height_cm":170,"weight_kg":65}'
   ```

   确认返回的 `id` 是 `1`。如果数据库已有其他用户，D 需把前端目前写死的 `user_id: 1` 改为实际用户 ID。
3. 在训练页选深蹲、开始、完成动作、结束。前端应使用 `training_ended.session.id` 调用 `GET /api/sessions/{id}`。重复结束或保存重试不应产生第二条历史记录。
