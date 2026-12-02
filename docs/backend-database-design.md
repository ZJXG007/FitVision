# FitVision C 模块数据库设计

使用 SQLite。默认数据库为 `backend/fitvision.db`，可通过环境变量 `FITVISION_DB` 指定其他路径。首次调用 `create_app()` 自动建表，启用外键约束。

## 表结构

| 表 | 主键及字段 | 关系与用途 |
| --- | --- | --- |
| `users` | `id`、`name`、`age`、`height_cm`、`weight_kg` | 用户资料；姓名必填 |
| `plans` | `id`、`user_id`、`exercise`、`target_reps`、`target_score` | `user_id` 外键指向用户；动作目标 |
| `sessions` | `id`、`training_id`、`user_id`、`exercise`、`started_at`、`ended_at`、`reps`、`score`、`tips` | `training_id` 唯一，防止结束消息重试产生重复记录；`tips` 为 JSON 字符串 |

`exercise` 使用 `squat`、`pushup`、`lunge`。时间使用 Unix 毫秒。REST API 查询训练记录时将 `tips` 从 JSON 字符串还原为数组。

当前采用 `CREATE TABLE IF NOT EXISTS` 初始化；后续若修改表结构，应增加迁移脚本，不能依赖重新建表更新已有数据库。
