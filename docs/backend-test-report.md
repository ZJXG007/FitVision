# FitVision C 模块测试记录

测试环境：Windows，Python 3.11，Flask 3.1.3，Flask-Sock 0.7.0。命令：

```powershell
python -m unittest -v backend.test_app backend.test_training_session backend.test_training_ws
```

本轮结果：7 项通过。覆盖用户与计划基本操作、训练结束保存、相同 `training_id` 幂等重试、首次保存失败后使用相同 payload 重试成功且历史仅一条、不同内容冲突、历史查询和删除、无效参数 JSON 错误、Vite 默认地址的 REST 跨域预检、暂停期间停止分析、恢复继续、WebSocket 画面帧与姿态帧编号对齐、意外断开释放帧源且不保存。

WebSocket 测试使用模拟分析器、模拟帧源和模拟连接。B 的 `analysis/` 已通过 PR #2 合入 `master`；合并到 C 分支后，`from analysis import ExerciseAnalyzer` 导入成功，B 的 17 项测试及 C 的 7 项测试通过。真实 A/B/摄像头联调和 D 的浏览器端显示仍待完成。
