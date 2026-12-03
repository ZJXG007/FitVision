# FitVision C 后端对接草案 v1

状态：供 B、D 在本文件的 PR 中确认。A 的格式以 `docs/pose-interface.md` 为准；B 的实际函数签名和输出格式收到后再定稿。

## REST API

基础路径 `/api`，JSON 请求与响应。错误统一为 `{"error":{"code":"VALIDATION_ERROR","message":"说明"}}`，不存在时返回 404。时间为 Unix 毫秒；动作类型暂定 `squat`、`pushup`、`lunge`。

开发环境允许 Vite 默认地址 `http://localhost:5173` 和 `http://127.0.0.1:5173` 跨域访问 `/api/*`。D 若使用其他端口，应先告知 C；WebSocket 直接连接 `ws://127.0.0.1:5000/ws/training`。

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| POST | `/api/users` | 新增用户 |
| GET / PUT | `/api/users/{id}` | 查询／修改用户 |
| POST | `/api/plans` | 新增计划和目标 |
| GET | `/api/plans?user_id={id}` | 查询计划 |
| PUT / DELETE | `/api/plans/{id}` | 修改／删除计划 |
| POST | `/api/sessions` | 保存已结束训练；同一 `training_id` 重试只产生一条记录 |
| GET | `/api/sessions?user_id={id}` | 按开始时间倒序查询历史 |
| GET / DELETE | `/api/sessions/{id}` | 查询／删除记录 |

请求及响应示例：

```http
POST /api/users
Content-Type: application/json

{"name":"小李","age":21,"height_cm":170,"weight_kg":65}
```

```json
{"id":1,"name":"小李","age":21,"height_cm":170,"weight_kg":65}
```

```http
POST /api/plans
Content-Type: application/json

{"user_id":1,"exercise":"squat","target_reps":20,"target_score":80}
```

```json
{"id":1,"user_id":1,"exercise":"squat","target_reps":20,"target_score":80}
```

```http
POST /api/sessions
Content-Type: application/json

{"training_id":"run-001","user_id":1,"exercise":"squat","started_at":1733100000000,"ended_at":1733100060000,"reps":20,"score":86,"tips":["下蹲时保持背部挺直"]}
```

```json
{"id":12,"training_id":"run-001","user_id":1,"exercise":"squat","started_at":1733100000000,"ended_at":1733100060000,"reps":20,"score":86,"tips":["下蹲时保持背部挺直"]}
```

## WebSocket 协议草案

路径 `/ws/training`。D 发送 `start`（带 `user_id`、`exercise`）、`pause`、`resume`、`end`；C 返回 `state`、`training_update`、`training_ended` 或 `error`。此路由已实现，实际 B 代码进入仓库后需做摄像头联调。

```json
{"type":"start","user_id":1,"exercise":"squat"}
```

启动成功后，C 先返回 `{"type":"state","state":"running","training_id":"run-001"}`。暂停与恢复分别发送 `{"type":"pause"}`、`{"type":"resume"}`，收到的 `state` 分别为 `paused`、`running`。结束发送 `{"type":"end"}`。

```json
{"type":"training_update","training_id":"run-001","frame_id":42,"timestamp":1733100000000,"image_jpeg_base64":"/9j/4AAQ...","pose":{"detected":true,"body_complete":true,"frame_width":640,"frame_height":480,"landmarks":{"left_shoulder":{"x":0.4,"y":0.3,"z":-0.1,"visibility":0.98,"valid":true}}},"analysis":{"exercise":"squat","phase":"down","count":3,"score":85,"tips":["保持背部挺直"]}}
```

上例的 `landmarks` 仅展示一个点；检测到人体时应按 A 的接口提供完整 33 点。B 已确认次数键为 `count`，其完整 `analysis` 原样转发。`frame_id` 和 `timestamp` 取自 B，画面和姿态在同一消息中对齐。`image_jpeg_base64` 是 JPEG 字节的 Base64 字符串，示例已省略其余内容。

实际结束响应包含完整的数据库记录，格式如下。D 可用 `session.id` 跳转结果页，并用 `GET /api/sessions/{id}` 或历史列表再次读取。

```json
{"type":"training_ended","training_id":"run-001","session":{"id":12,"training_id":"run-001","user_id":1,"exercise":"squat","started_at":1733100000000,"ended_at":1733100060000,"reps":20,"score":86,"tips":["保持背部挺直"]}}
```

启动命令已在 Windows PowerShell 验证：仓库根目录运行 `python -m pip install -r requirements.txt`、`python -m backend.app`，服务监听 `127.0.0.1:5000`。本机 `POST /api/users` 返回 201。真实训练还要求 B 将 `analysis/` 按目录提交到仓库，并安装摄像头所需依赖。

## 首轮画面方案

C 独占摄像头，调用 `vision.main.pose_frames()`。A 返回未镜像的 BGR 帧；C 将同一帧编码为 JPEG Base64，放在 `training_update.image_jpeg_base64` 中。D 解码显示画面，按原始未镜像坐标绘制骨骼。此方案便于首轮联调；大尺寸画面或高帧率下需要评估传输开销。

## 训练结束与异常断开

正常结束时，C 先停止取帧并释放摄像头，再用唯一 `training_id` 保存一条汇总记录，在 `training_ended.session.id` 返回记录 ID。如果首次保存失败，C 缓存原始 payload，保持连接并返回 `TRAINING_ERROR`；D 可再次发送 `{"type":"end"}`，C 使用同一个 `training_id` 和完全相同的 payload 重试，不重新分析帧。相同 `training_id` 的成功重试只产生一条记录。意外断开时释放摄像头，**不自动保存为完整训练**；是否保留部分成绩请 D 和组长确认。

## 请 B、D 在 PR 回复

- B：分析函数的调用方式、每次新训练重置计数的方法、一条真实 JSON、`count` 和 `phase` 字段是否采用以上格式。
- D：上述 REST 字段是否足够；确认 JPEG Base64 同消息传输、未镜像显示和骨骼叠加；开始、暂停、恢复、结束的交互；断开后是否保留部分成绩。

## B 模块已确认的调用约定（2026-12-02）
每次 start 新建 ExerciseAnalyzer(exercise)；逐帧调用 analyze(pose)，直接转发完整 analysis。暂停和恢复分别调用 pause()/resume()。frame_id、timestamp 直接取 B 的输出；次数统一用 count。结束时调用 build_session_payload(training_id, user_id, started_at, ended_at)，将其结果保存到 /api/sessions。同一 training_id 重试仍只保存一条记录。意外断开释放摄像头，首轮不保存为完整训练。B 的 `analysis/` 已通过 PR #2 合入 `master`，并在 C 分支验证可导入；真实摄像头与前端页面仍待联调。
