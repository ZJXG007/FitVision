# 深蹲 3 次、56 分：评分核对数据交接

## 已有数据与限制

A 在 `integration/cd` 的 `d235420` 上，用 `user_id=1` 完成了一轮深蹲，结果页显示 3 次、56 分。训练摘要保存在启动后端所用的 SQLite 数据库中，可通过 REST API 导出。本机 C 的数据库只含先前 0 次和 14 次训练；A 的 3 次记录须在 A 的后端实例上查询。

当前后端仅保存 `build_session_payload()` 生成的摘要。`training_update` 随 WebSocket 实时发送，但不写入日志；`build_report()` 未在结束训练时调用或保存。因此历史训练无法从数据库恢复逐帧 `pose`、完整 `analysis`、`rep_scores` 或 `reps_detail`。

### 当前核查结果（A 尚未提供数据库或 JSON）

| 数据 | 当前状态 | 下一步 |
| --- | --- | --- |
| A 的 3 次、56 分训练记录 JSON | **尚未拿到**。A 的结果页证明当时能查到记录，但 C 无法访问 A 电脑上的数据库，不能声称已导出。 | A 在原后端实例按下方命令查历史、核对时间，再导出单条 JSON 发给 C 和 B。 |
| `session.id`、`training_id`、训练时间 | **尚未拿到确切值**；这些字段属于训练记录，可从 A 导出的 JSON 获得。 | 导出时同时注明本机开始、结束时间，与录屏核对。 |
| 三次深蹲期间的逐帧 `training_update` | **缺失**；当前实现只实时发送，不写入数据库或日志。 | 若 B 需要，先确定采集字段，再录一轮并保存 JSONL。 |
| `build_report()` 的 `rep_scores`、`reps_detail` | **缺失**；当前结束流程未调用或保存报告。 | 若 B 需要，先增加可选报告采集，再录一轮。 |

给 A 的当前进度说明：**“你这轮的摘要记录还需从你运行后端的电脑导出；我这里没有它的 JSON、session.id 或 training_id。旧训练的逐帧消息和 build_report 没有保存，无法事后补出。请先按下方命令把单条训练记录及时间给我；B 若需要逐帧评分依据，我们先约定采集方式，再请你复测。”**

## 请 A 导出已有记录

在运行该轮后端的电脑上，保持后端启动，打开 PowerShell：

```powershell
$base = 'http://127.0.0.1:5000'
$history = Invoke-RestMethod "$base/api/sessions?user_id=1"
$history | Select-Object id,training_id,exercise,reps,score,started_at,ended_at | Format-Table
```

先按 3 次、56 分及录屏时间定位对应行；若有多条符合条件，须用时间区分，不要仅按次数和分数猜测。然后将下方 `<id>` 换成该行的 `id`：

```powershell
$record = Invoke-RestMethod "$base/api/sessions/<id>"
$record | ConvertTo-Json -Depth 20 | Set-Content -Encoding UTF8 ".\squat-3-reps-session-<id>.json"
$record | Select-Object id,training_id,started_at,ended_at,reps,score
```

`started_at`、`ended_at` 是 Unix 毫秒时间戳。可转为本机时间与录屏核对：

```powershell
[DateTimeOffset]::FromUnixTimeMilliseconds($record.started_at).ToLocalTime()
[DateTimeOffset]::FromUnixTimeMilliseconds($record.ended_at).ToLocalTime()
```

请把单条 JSON、`session.id`、`training_id`、开始与结束的本机时间一起交给 B。避免把其他训练记录或整个数据库发出去。

## 复测前由 C 与 B 确认

1. 采集每个 `training_update` 的 `training_id`、`frame_id`、`timestamp`、完整 `pose`、完整 `analysis`，按 `frame_id` 升序存为 JSONL；剔除 `image_jpeg_base64`，避免巨大的画面数据文件。
2. 结束时保存 `build_report()` 的原始输出，至少保留 `rep_scores`、`reps_detail`，并保留相同的 `training_id` 以关联数据库记录与录屏。
3. 确认 B 是否还需要每帧原始关键点以外的角度、扣分项、评分中间量。若需要，应在复测前确定字段，避免再次录制仍无法复盘。
4. A 按固定动作与录屏流程重新做 3 次深蹲；交付录屏、单条 session JSON、逐帧 JSONL 和报告 JSON。C 校验所有文件的 `training_id` 一致、`frame_id` 连续递增、最终计数为 3。

在 B 确认采集字段后，C 再实现可选的调试落盘，避免默认训练持续记录大量姿态数据。
