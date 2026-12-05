# B 模块接口说明

## 1. 输入：A→B 姿态帧

每一帧调用一次：

```python
result = analyzer.analyze(pose)
```

`pose` 必须采用 A 的 `pose-interface.md` 格式。B 使用其中的
`timestamp`、`frame_width`、`frame_height` 和 `landmarks`。关键点必须含
`x/y/valid`；B 只读取当前动作真正需要的关节，不强制整帧
`body_complete=true`。

```json
{
  "timestamp": 1733100000000,
  "frame_width": 640,
  "frame_height": 480,
  "detected": true,
  "body_complete": true,
  "landmarks": {
    "left_hip": {"x": 0.42, "y": 0.55, "z": -0.1, "visibility": 0.98, "valid": true},
    "left_knee": {"x": 0.40, "y": 0.72, "z": -0.1, "visibility": 0.97, "valid": true},
    "left_ankle": {"x": 0.41, "y": 0.90, "z": -0.1, "visibility": 0.96, "valid": true}
  }
}
```

## 2. 创建、暂停、重置

```python
from analysis import ExerciseAnalyzer

analyzer = ExerciseAnalyzer("squat")  # squat / pushup / lunge
analyzer.pause()
analyzer.resume()
analyzer.reset()                       # 清空次数、分数和逐次动作明细
```

`analyze()` 返回字段与 C 的实时协议兼容；`analysis` 可原样放入
`training_update`：

```json
{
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
  "metrics": {
    "knee_angle": 104.2,
    "left_knee_angle": 104.2,
    "right_knee_angle": 106.1,
    "knee_difference": 1.9,
    "torso_lean_degrees": 8.4,
    "knee_ankle_width_ratio": 1.03
  },
  "issues": ["SQUAT_DEPTH_SHALLOW"],
  "frame_id": 42,
  "timestamp": 1733100000000,
  "paused": false
}
```

字段约定：

| 字段 | 说明 |
| --- | --- |
| `phase` | `up` 或 `down`，不依赖中文，便于 D 展示和样式切换 |
| `count` | 已完成的标准动作次数，仅在完整下沉后回升时增加 |
| `score` | 当前质量分；完成动作的帧使用该次动作得分 |
| `tips` | 当前纠正建议；完成动作时为该次动作汇总建议 |
| `rep_completed` | 当前帧是否刚好完成一次动作 |
| `metrics` | 用于训练报告和曲线展示的角度/幅度指标 |
| `issues` | 稳定的英文错误代码，可直接做国际化或样式映射 |
| `ready` | 当前动作所需关键关节是否有效 |
| `frame_id` | 本次训练中从 1 递增的有效分析帧号 |

关节缺失时 `ready=false`、`reason` 给出中文原因，不推进动作状态、也不增加
次数。暂停时 `analyze()` 返回上一结果且 `paused=true`，不增加 `frame_id`。

动作完成时，`rep_score`、`tips`、`metrics` 和 `issues` 使用同一组稳健低位
评价，不再混用站起瞬间的指标。稳健评价会先过滤帧间角度突跳，再取最低阶段
最多 5 帧的中位数。

动作完成还要求连续 3 帧、至少 100ms 的可靠站起确认。低位有效帧少于 3 帧时
会返回 `POSE_DATA_INSUFFICIENT` 并提示调整取景，但已确认的动作次数仍保留。
两次有效计数至少间隔 1.2 秒，较快的回弹不会重复增加 `count`。
俯卧撑的 `metrics` 额外提供：

- `reliable_arm`：用于计数的主手臂；
- `arm_confidence`：该手臂肩、肘、腕的最低可见度；
- `shoulder_height`：肩到手腕的归一化垂直高度；
- `shoulder_height_ratio`：相对支撑状态参考高度的比例。

俯卧撑在训练开始后需要连续 5 帧可靠撑起姿势才会启用计数。下放期间关键点
连续丢失超过 500ms 会返回 `REP_CANCELLED_POSE_GAP`，取消当前动作；恢复后
必须重新完成撑起确认。

## 3. B→C 训练汇总

```python
payload = analyzer.build_session_payload(
    training_id="run-001",
    user_id=1,
    started_at=1733100000000,
    ended_at=1733100060000,
)
```

```json
{
  "training_id": "run-001",
  "user_id": 1,
  "exercise": "squat",
  "started_at": 1733100000000,
  "ended_at": 1733100060000,
  "reps": 20,
  "score": 86,
  "tips": ["下蹲深度不足，尝试让大腿接近平行地面"]
}
```

该字典可直接作为 C 的 `POST /api/sessions` JSON。综合分优先取所有有效
重复得分的平均分；未完成重复时取有效帧平均分。`tips` 取出现频率最高的
三条已完成动作建议，不收集下降途中的瞬时提示。

## 4. C 的 WebSocket 调用位置

```python
analysis = analyzer.analyze(pose)
message = {
    "type": "training_update",
    "training_id": training_id,
    "frame_id": analysis["frame_id"],
    "timestamp": analysis["timestamp"],
    "pose": pose,
    "analysis": analysis,
}
```

C 不需要解析 B 的内部角度逻辑，只需转发 `analysis`。结束训练时停止取帧并
调用 `build_session_payload()` 保存一次记录。

## 5. 可选动作提示分类

```python
from analysis import classify_exercise
hint = classify_exercise(pose)
```

返回 `exercise/confidence/metrics`。该分类器适合演示或训练前的动作建议；
正式计数必须使用 UI/训练计划中已选动作创建 `ExerciseAnalyzer`，避免单帧
视角变化导致动作类型切换和计数串组。
