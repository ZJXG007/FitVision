# FitVision B 模块接口交接说明

文档版本：v1.0  
交接模块：成员 B——运动识别与智能评估算法  
适用项目：基于 MediaPipe 的 FitVision AI 智能健身与运动姿态评估系统  
交接对象：成员 A、成员 C、成员 D、项目整合负责人

## 1. 交接目的

本文档用于明确 B 模块与其余模块之间的数据边界。完成交接后：

- A 只需要按约定把每帧姿态字典传给 B。
- C 只需要把 B 返回的 `analysis` 放入实时消息，并在训练结束时保存 B 生成的汇总数据。
- D 直接使用 `phase/count/score/tips/metrics` 展示训练状态。
- B 不负责读取摄像头、绘制最终网页、保存数据库或控制前端页面。

正式训练时必须先确定动作类型：

| 页面动作 | `exercise` 参数 |
| --- | --- |
| 深蹲 | `squat` |
| 俯卧撑 | `pushup` |
| 弓步 | `lunge` |

动作类型由用户选择或训练计划传入。`classify_exercise()` 只作为动作提示功能，
不要在已开始计数的训练中自动切换动作类型，否则不同动作的次数可能混在一起。

## 2. 整体调用关系

```text
A：摄像头 + MediaPipe Pose
        │
        │ pose：33 个关键点、画面尺寸、时间戳
        ▼
B：ExerciseAnalyzer
        │
        │ analysis：阶段、次数、评分、指标、纠错建议
        ▼
C：WebSocket 转发 + SQLite 保存
        │
        │ training_update / training_ended
        ▼
D：Vue 页面展示与 ECharts 图表
```

B 模块入口文件：

```text
analysis/analyzer.py
```

对外主要使用：

```python
from analysis import ExerciseAnalyzer
```

## 3. A → B：姿态帧输入

### 3.1 调用方式

A 已有生成器：

```python
from vision.main import pose_frames

frames = pose_frames(camera_index=0)
try:
    for frame, pose in frames:
        # frame 用于显示
        # pose 传给 B
        analysis = analyzer.analyze(pose)
finally:
    frames.close()
```

约束：

1. `frame` 是 OpenCV BGR 图像，由 C/D 或演示程序显示。
2. `pose` 必须是 A 的 `pose-interface.md` 中定义的字典。
3. 每一帧调用一次 `analyze(pose)`，同一分析器实例不要跨训练复用。
4. A 已经负责关键点平滑和无效点过滤，B 不再重复平滑。
5. B 只使用当前动作需要的关键点，不强制整段视频始终满足
   `body_complete=true`。

### 3.2 输入字典示例

下面为缩短示例，正式输入应包含 A 约定的 33 个关键点：

```json
{
  "timestamp": 1733100000000,
  "frame_width": 640,
  "frame_height": 480,
  "detected": true,
  "body_complete": true,
  "landmarks": {
    "left_shoulder": {
      "x": 0.42,
      "y": 0.30,
      "z": -0.10,
      "visibility": 0.98,
      "valid": true
    },
    "left_hip": {
      "x": 0.42,
      "y": 0.55,
      "z": -0.10,
      "visibility": 0.98,
      "valid": true
    },
    "left_knee": {
      "x": 0.40,
      "y": 0.72,
      "z": -0.10,
      "visibility": 0.97,
      "valid": true
    },
    "left_ankle": {
      "x": 0.41,
      "y": 0.90,
      "z": -0.10,
      "visibility": 0.96,
      "valid": true
    }
  }
}
```

### 3.3 输入字段要求

| 字段 | 类型 | B 是否使用 | 要求 |
| --- | --- | --- | --- |
| `timestamp` | integer | 是 | Unix 毫秒时间戳 |
| `frame_width` | number | 是 | 大于 0 |
| `frame_height` | number | 是 | 大于 0 |
| `detected` | boolean | 仅辅助判断 | 是否检测到人体 |
| `body_complete` | boolean | 否 | B 会单独检查动作所需关节 |
| `landmarks` | object | 是 | 关键点名称为 MediaPipe 小写名称 |
| `x/y` | number/null | 是 | A 归一化坐标，原点左上 |
| `z` | number/null | 否 | 当前二维角度主要使用 x/y |
| `visibility` | number | 仅参考 | 0–1 |
| `valid` | boolean | 是 | B 只使用 `valid=true` 的点 |

注意：A 的 `x/y` 是归一化坐标。B 会先根据 `frame_width/frame_height` 换算成
像素坐标再计算夹角，因此 16:9、4:3 等非正方形画面不会产生比例误差。

### 3.4 姿态不完整时的约定

如果动作所需关键点缺失：

- `analyze()` 不会抛出异常。
- 返回 `ready=false`。
- `reason` 说明缺少什么，例如“髋、膝、踝关键点不完整”。
- 不推进动作状态，不增加次数。
- C 仍可转发这一帧；D 显示“请调整位置”，不需要自行判断动作。

## 4. B 分析器生命周期

### 4.1 开始训练

每次收到 C 的 `start` 消息时新建实例：

```python
from analysis import ExerciseAnalyzer

analyzer = ExerciseAnalyzer(exercise)
```

不要在上一组训练结束后直接继续使用旧实例，否则次数和前一次评分会累计。

### 4.2 实时分析

```python
analysis = analyzer.analyze(pose)
```

同一实例应当串行调用，不要在多个线程中同时处理同一组的帧。

### 4.3 暂停

```python
analyzer.pause()
```

建议 C 在暂停期间停止取帧或至少停止调用 `analyze()`。暂停状态下如果仍然传入
姿态帧，B 会返回上一结果并标记 `paused=true`，不会增加次数或帧号。

### 4.4 恢复

```python
analyzer.resume()
```

### 4.5 重置

```python
analyzer.reset()
```

重置会清空次数、阶段、评分、纠错统计和逐次动作明细。正常情况下，新建训练
推荐直接新建 `ExerciseAnalyzer`；只有复用同一个对象时才调用 `reset()`。

## 5. B → C/D：单帧统一输出

`analysis` 是 B 的主要输出，字段如下：

```json
{
  "exercise": "squat",
  "phase": "down",
  "count": 3,
  "score": 85,
  "tips": [
    "下蹲深度不足，尝试让大腿接近平行地面"
  ],
  "rep_completed": false,
  "rep_score": null,
  "rep_index": null,
  "ready": true,
  "reason": "",
  "metrics": {
    "knee_angle": 104.2,
    "left_knee_angle": 104.2,
    "right_knee_angle": 106.1,
    "knee_difference": 1.9,
    "torso_lean_degrees": 8.4,
    "knee_ankle_width_ratio": 1.03
  },
  "issues": [
    "SQUAT_DEPTH_SHALLOW"
  ],
  "frame_id": 42,
  "timestamp": 1733100000000,
  "paused": false
}
```

### 5.1 通用字段

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `exercise` | string | `squat/pushup/lunge` |
| `phase` | string | `up` 或 `down` |
| `count` | integer | 已完成动作次数，半程动作不计入 |
| `score` | integer | 当前评分，范围 0–100 |
| `tips` | string[] | 当前中文纠正建议 |
| `rep_completed` | boolean | 当前帧是否刚好完成一次动作 |
| `rep_score` | integer/null | 刚完成动作的分数；其他帧为 null |
| `rep_index` | integer/null | 刚完成动作的序号；其他帧为 null |
| `ready` | boolean | 当前动作所需关节是否有效 |
| `reason` | string | 无法分析时的中文原因 |
| `metrics` | object | 当前角度和运动幅度指标 |
| `issues` | string[] | 稳定英文错误代码 |
| `frame_id` | integer | 本次训练活动帧号，从 1 递增 |
| `timestamp` | integer | 与 A 输入帧相同的毫秒时间戳 |
| `paused` | boolean | 当前是否为暂停时返回的缓存结果 |

### 5.2 三种动作的 `metrics`

深蹲：

```json
{
  "knee_angle": 92.0,
  "left_knee_angle": 92.0,
  "right_knee_angle": 94.0,
  "knee_difference": 2.0,
  "torso_lean_degrees": 9.0,
  "knee_ankle_width_ratio": 1.02
}
```

俯卧撑：

```json
{
  "elbow_angle": 88.0,
  "left_elbow_angle": 87.0,
  "right_elbow_angle": 89.0,
  "elbow_difference": 2.0,
  "body_alignment_angle": 172.0,
  "reliable_arm": "left",
  "arm_confidence": 0.96,
  "shoulder_height": 0.12,
  "shoulder_height_ratio": 0.71
}
```

俯卧撑计数不再只依赖肘角。下放允许可信侧肘角≤115°且肩高降至参考值的
85%以下，或肩高≤65%连续3帧；撑起允许可信侧肘角≥145°或肩高恢复至88%。
评分仍使用严格的80°–95°肘角区间。

弓步：

```json
{
  "front_knee_angle": 91.0,
  "left_knee_angle": 91.0,
  "right_knee_angle": 128.0,
  "lead_side": "left",
  "torso_lean_degrees": 7.0,
  "shin_lean_degrees": 12.0
}
```

### 5.3 错误代码

| 错误代码 | 中文含义 |
| --- | --- |
| `POSE_NOT_READY` | 动作所需关节不完整 |
| `POSE_DATA_INSUFFICIENT` | 低位阶段有效帧不足，需要调整取景 |
| `SQUAT_DEPTH_SHALLOW` | 深蹲深度不足 |
| `SQUAT_DEPTH_EXCESSIVE` | 下蹲过深 |
| `SQUAT_ASYMMETRY` | 双腿屈曲不一致 |
| `SQUAT_BACK_LEAN` | 背部前倾明显 |
| `SQUAT_BACK_LEAN_MILD` | 上身略前倾 |
| `SQUAT_KNEE_VALGUS` | 双膝有内扣趋势 |
| `PUSHUP_DEPTH_SHALLOW` | 俯卧撑下放深度不足 |
| `PUSHUP_BODY_NOT_STRAIGHT` | 肩、髋、踝没有保持直线 |
| `PUSHUP_ARM_ASYMMETRY` | 两侧手臂发力不一致 |
| `LUNGE_DEPTH_SHALLOW` | 弓步下蹲略浅 |
| `LUNGE_TORSO_LEAN` | 弓步上身过度前倾 |
| `LUNGE_KNEE_FORWARD` | 前膝前移过多 |

D 可以直接展示 `tips`，也可以用 `issues` 做图标、颜色和国际化映射。建议不要
解析中文提示来决定业务逻辑。

## 6. C → D：WebSocket 实时消息

C 收到 B 的 `analysis` 后，建议发送以下消息：

```python
message = {
    "type": "training_update",
    "training_id": training_id,
    "frame_id": analysis["frame_id"],
    "timestamp": analysis["timestamp"],
    "pose": pose,
    "analysis": analysis,
}
```

完整示例：

```json
{
  "type": "training_update",
  "training_id": "run-001",
  "frame_id": 42,
  "timestamp": 1733100000000,
  "pose": {
    "timestamp": 1733100000000,
    "frame_width": 640,
    "frame_height": 480,
    "detected": true,
    "body_complete": true,
    "landmarks": {}
  },
  "analysis": {
    "exercise": "squat",
    "phase": "down",
    "count": 3,
    "score": 85,
    "tips": ["下蹲深度不足，尝试让大腿接近平行地面"],
    "rep_completed": false,
    "rep_score": null,
    "rep_index": null,
    "ready": true,
    "reason": "",
    "metrics": {},
    "issues": ["SQUAT_DEPTH_SHALLOW"],
    "frame_id": 42,
    "timestamp": 1733100000000,
    "paused": false
  }
}
```

说明：

- `pose` 是 A 的原始未镜像坐标，D 用它绘制骨骼。
- `analysis` 是 B 的原始结果，C 不要再拆分或重新计算次数。
- 如果需要传输画面，C 应保证画面、`pose`、`analysis` 使用同一个
  `training_id/frame_id/timestamp`。
- 视频帧的具体二进制传输方式由 C 和 D 在联调时确定。
- B 不直接向 WebSocket 写数据，也不依赖 Flask 或 WebSocket 库。

## 7. 训练结束：B → C 数据库保存

训练正常结束时，C 调用：

```python
payload = analyzer.build_session_payload(
    training_id="run-001",
    user_id=1,
    started_at=1733100000000,
    ended_at=1733100060000,
)
```

返回：

```json
{
  "training_id": "run-001",
  "user_id": 1,
  "exercise": "squat",
  "started_at": 1733100000000,
  "ended_at": 1733100060000,
  "reps": 20,
  "score": 86,
  "tips": [
    "下蹲深度不足，尝试让大腿接近平行地面",
    "双腿屈曲不一致，保持两侧均衡发力"
  ]
}
```

该字典可直接作为现有后端接口的请求体：

```http
POST /api/sessions
Content-Type: application/json
```

字段要求：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `training_id` | string | 一次训练的唯一标识 |
| `user_id` | integer | 已存在的用户 ID |
| `exercise` | string | `squat/pushup/lunge` |
| `started_at` | integer | 开始时间，Unix 毫秒 |
| `ended_at` | integer | 结束时间，Unix 毫秒 |
| `reps` | integer | 有效动作总次数 |
| `score` | integer | 本组综合评分 |
| `tips` | string[] | 本组出现频率最高的纠正建议 |

综合评分规则：

1. 有有效动作时，取每次稳健动作得分的平均值，并四舍五入到整数。
2. 没有完成动作时，取有效分析帧的平均分。
3. `tips` 只汇总已完成动作的稳健评价，最多返回三条，不收集站起和下降途中
   的瞬时提示。
4. 没有错误时返回鼓励语；没有有效动作时提示调整位置后重试。

`started_at/ended_at` 可以省略，此时使用 B 记录的首帧和最后一帧时间；但正式
保存时建议由 C 明确传入，使数据库时间与训练会话一致。

## 8. 完整训练报告

需要向前端结果页或实验报告提供更多信息时，调用：

```python
report = analyzer.build_report(
    training_id="run-001",
    user_id=1,
    started_at=1733100000000,
    ended_at=1733100060000,
)
```

`report` 除数据库字段外，还包含：

| 字段 | 说明 |
| --- | --- |
| `duration_ms` | 训练时长，毫秒 |
| `frames` | 收到的分析帧数 |
| `valid_frames` | 动作关键点可用的帧数 |
| `rep_scores` | 每次有效动作的评分列表 |
| `reps_detail` | 每次动作的时间、最低角度、指标和纠正建议 |

`reps_detail` 示例：

```json
[
  {
    "index": 1,
    "timestamp": 1733100012000,
    "score": 88,
    "score_penalty": 12,
    "lowest_angle": 93.5,
    "lowest_frame_id": 256,
    "lowest_timestamp": 1733100011980,
    "metrics": {
      "knee_angle": 93.5,
      "torso_lean_degrees": 12.4
    },
    "score_components": {
      "depth": 100.0,
      "posture": 84.0,
      "symmetry": 95.0,
      "knee_tracking": 100.0
    },
    "issues": [],
    "tips": [],
    "filtered_jump_count": 0,
    "valid_depth_frames": 4,
    "data_reliable": true
  }
]
```

`reps_detail` 的评分规则：先过滤单帧角度突跳，再取最低阶段最多 5 帧的中位数。
`score_penalty` 为 `100 - score`；`score_components` 和 `issues` 与稳健指标
使用同一份数据。`valid_depth_frames` 表示用于稳健评估的低位有效帧数，
少于 3 帧时 `data_reliable=false`，并给出 `POSE_DATA_INSUFFICIENT`。

只有 `build_session_payload()` 的字段应直接用于 `POST /api/sessions`；
`build_report()` 用于 B 测试报告、训练结果页和 D 的图表数据，不应原样写入
SQLite 的训练记录表。

## 9. C 后端参考接入代码

```python
from analysis import ExerciseAnalyzer
from vision.main import pose_frames


def run_training(training_id: str, user_id: int, exercise: str):
    analyzer = ExerciseAnalyzer(exercise)
    frames = pose_frames(0)
    try:
        for frame, pose in frames:
            analysis = analyzer.analyze(pose)

            # C 将 frame、pose、analysis 通过 WebSocket 发给 D
            send_training_update(
                training_id=training_id,
                frame=frame,
                pose=pose,
                analysis=analysis,
            )
    finally:
        frames.close()

    payload = analyzer.build_session_payload(training_id, user_id)
    session = save_training_session(payload)
    return {
        "type": "training_ended",
        "session": session,
        "report": analyzer.build_report(training_id, user_id),
    }
```

示例中的 `send_training_update()` 和 `save_training_session()` 由 C 实现。
B 不依赖它们的内部实现。

异常处理建议：

```python
try:
    analysis = analyzer.analyze(pose)
except ValueError as error:
    # 时间戳或输入格式错误，应发送 error 消息并停止本组训练
    send_error(f"姿态数据格式错误：{error}")
    break
```

`ready=false` 是正常的“关键点未进入画面”状态，不应作为程序异常处理。

## 10. D 前端字段使用建议

| 页面位置 | 使用字段 |
| --- | --- |
| 骨架叠加 | `pose.landmarks` |
| 动作名称 | `analysis.exercise` |
| 动作阶段 | `analysis.phase` |
| 实时次数 | `analysis.count` |
| 实时评分 | `analysis.score` |
| 纠错提示 | `analysis.tips` |
| 完成反馈 | `analysis.rep_completed` |
| 动作角度曲线 | `analysis.metrics` |
| 占位提示 | `analysis.reason` |
| 训练结果图 | `report.reps_detail/rep_scores` |

D 不需要自己判断动作是否完成，也不应根据角度重新计算次数。若发现显示与实际
动作不一致，应先检查 A 的坐标视角和 B 的 `issues/metrics`，不要在 Vue 中再写
一套计数逻辑。

## 11. 联调顺序

建议严格按照以下顺序联调：

1. A 单独运行 `vision.main`，确认摄像头和 33 个关键点正常。
2. 将 A 的 `(frame, pose)` 输入 B，确认 `analysis.ready=true`。
3. 分别做深蹲、俯卧撑、弓步完整动作各 3 次，确认 `count` 每次只增加 1。
4. 做半程动作，确认 `count` 不增加。
5. 检查 `phase` 是否能从 `up` 进入 `down`，并回到 `up`。
6. 检查 `tips` 和 `issues` 是否在错误姿态时出现。
7. C 将 `pose + analysis` 通过 WebSocket 发给 D，检查 `frame_id/timestamp`
   是否对齐。
8. 训练结束调用 `build_session_payload()`，确认 `/api/sessions` 返回记录。
9. D 刷新历史页，确认次数、评分和建议正确显示。
10. 重新提交相同 `training_id`，确认后端不会产生重复记录。

## 12. 验收检查表

| 编号 | 检查项 | 通过标准 |
| --- | --- | --- |
| B-01 | 摄像头帧输入 | 不出现 NaN 或序列化异常 |
| B-02 | 非正方形画面 | 角度使用像素比例换算 |
| B-03 | 深蹲计数 | 完整重复 +1，半程不计数 |
| B-04 | 俯卧撑计数 | 完整重复 +1，身体不直有提示 |
| B-05 | 弓步计数 | 两侧都站起才完成一次 |
| B-06 | 关键点缺失 | `ready=false`，程序不崩溃 |
| B-07 | 实时接口 | 包含 C 需要的 `phase/count/score/tips` |
| B-08 | 结束保存 | `build_session_payload()` 字段通过 C 校验 |
| B-09 | 训练报告 | 包含逐次分数、角度和建议 |
| B-10 | 独立演示 | `demos/demo_synthetic.py` 三种动作均可运行 |

测试命令：

```powershell
python -m unittest discover -s tests -v
python -m demos.demo_synthetic --exercise squat
python -m demos.demo_synthetic --exercise pushup
python -m demos.demo_synthetic --exercise lunge
```

当前自动化测试结果：27 项全部通过。

## 13. 已知边界和注意事项

1. 该系统是二维单摄像头训练辅助，不能替代专业教练、医生或康复师。
2. MediaPipe 关键点抖动、遮挡、侧面视角和广角镜头会降低角度判断稳定性。
3. 深蹲膝内扣只在双踝横向间距足够时判断，完全侧面视角会自动跳过。
4. 弓步正式计数以页面上用户选择的 `exercise="lunge"` 为准。
5. 自动动作分类只适合提示，不适合在训练中切换计数状态机。
6. 训练结束、暂停、恢复和开始事件由 C 控制；B 只负责算法状态。
7. 每个训练组必须使用唯一 `training_id`，保存失败时不要重新初始化算法并重放
   视频帧，应使用同一个 payload 和后端幂等机制重试。

## 14. 接口修改规则

如果后续需要增加字段：

1. 先修改 B 的 `analysis/analyzer.py` 和本文件。
2. 新字段必须保持 JSON 可序列化，不得出现 NaN、Infinity 或 NumPy 专用类型。
3. 不得删除现有的 `phase/count/score/tips`；这些是 C/D 已使用的稳定字段。
4. 新增错误代码时必须补充中文 `tips`，前端不能依赖代码顺序。
5. 修改数据库字段时必须同步修改 C 的 `POST /api/sessions` 校验和本文档。
6. 接口变更后重新执行 27 项测试和三种合成动作演示。

## 15. 文件索引

| 文件 | 用途 |
| --- | --- |
| `analysis/analyzer.py` | 统一分析器和训练汇总入口 |
| `analysis/angles.py` | 关节角和躯干角计算 |
| `analysis/movements/base.py` | 次数状态机与防抖 |
| `analysis/movements/squat.py` | 深蹲算法 |
| `analysis/movements/pushup.py` | 俯卧撑算法 |
| `analysis/movements/lunge.py` | 弓步算法 |
| `demos/demo_camera.py` | 与 A 联动的真实摄像头演示 |
| `demos/demo_synthetic.py` | 独立运行 B 的合成动作演示 |
| `docs/interface.md` | 技术接口示例 |
| `docs/algorithm-design.md` | 算法设计与阈值说明 |
| `docs/test-report.md` | 测试记录 |
| `tests/` | 自动化测试 |

接口问题排查时，请同时提供：动作类型、问题帧的 `pose` JSON、B 返回的
`analysis` JSON、镜头方向和对应画面截图。这样可以快速判断问题位于 A 的
关键点、B 的阈值，还是 C/D 的字段传递。
