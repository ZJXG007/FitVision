# FitVision

基于 MediaPipe 的 AI 智能健身与运动姿态评估系统。当前交付 A 的视觉模块及 A→B 接口。B 的动作算法、C 的 Flask/SQLite/WebSocket 和 D 的 Vue 前端在小组联调时接入。

## Windows 启动视觉演示

在 FitVision 项目根目录的 PowerShell 中运行：

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m vision.main
```

按 Q 或 Esc 退出。如果默认摄像头打不开，可加 `--camera 1`。加 `--json` 可在终端输出每帧数据。

- [A → B 姿态接口](docs/pose-interface.md)
- [视觉模块测试记录](docs/vision-test-report.md)
- [小组联调与提交清单](docs/submission.md)
