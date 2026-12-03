# 成员 B 交付清单

| 课程任务 | 对应文件 |
| --- | --- |
| 关节角计算函数 | `analysis/angles.py` |
| 深蹲状态机 | `analysis/movements/squat.py` |
| 俯卧撑状态机 | `analysis/movements/pushup.py` |
| 弓步状态机 | `analysis/movements/lunge.py` |
| 次数统计、动作幅度与阶段 | `analysis/movements/base.py` 及各动作模块 |
| 错误检测和纠正建议 | 三个动作模块中的 `Finding` |
| 动作评分 | `analysis/scoring.py` 及各动作模块 |
| 统一输出 | `analysis/analyzer.py` |
| B→C 接口 | `analysis/analyzer.py` 的 `build_session_payload` |
| 测试 | `tests/` |
| 独立演示 | `demos/demo_synthetic.py` |
| 摄像头演示 | `demos/demo_camera.py` |
| 接口与算法文档 | `docs/interface.md`、`docs/algorithm-design.md` |
| 实验测试报告 | `docs/test-report.md` |

## 联调交接说明

1. A 每帧把 `pose` 传给 B 的 `analyzer.analyze(pose)`。
2. C 把 A 的 `pose` 和 B 返回的 `analysis` 放入 `training_update` 发给 D。
3. 收到开始命令时 C 创建新的 `ExerciseAnalyzer(exercise)`，暂停/恢复调用
   `pause/resume`，结束训练调用 `build_session_payload` 保存 SQLite 记录。
4. D 直接展示 `phase/count/score/tips/metrics`，用 `rep_completed` 做完成反馈。
5. 真实摄像头演示前，分别录制深蹲、俯卧撑、弓步各 3–5 次作为联调素材。
