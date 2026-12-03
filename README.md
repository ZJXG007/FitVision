# FitVision

基于 MediaPipe 的 AI 智能健身与运动姿态评估系统。当前交付 A 的视觉模块及 A→B 接口。B 的动作算法、C 的 Flask/SQLite/WebSocket 和 D 的 Vue 前端在小组联调时接入。

## Windows 启动视觉演示

在 FitVision 项目根目录的 PowerShell 中运行：

```powershell
py -3.11 -m venv "$env:USERPROFILE\fitvision-venv"
& "$env:USERPROFILE\fitvision-venv\Scripts\python.exe" -m pip install -r requirements.txt
& "$env:USERPROFILE\fitvision-venv\Scripts\python.exe" -m vision.main
```

请将虚拟环境放在纯英文路径下，避免 MediaPipe 在 Windows 上读取模型文件失败。若 Windows 用户目录含中文，请将上述命令中的虚拟环境路径统一换成你有写入权限的英文路径。项目仍可放在原目录。

按 Q 或 Esc 退出。如果默认摄像头打不开，可加 `--camera 1`。加 `--json` 可在终端输出每帧数据。

- [A → B 姿态接口](docs/pose-interface.md)
- [视觉模块测试记录](docs/vision-test-report.md)
- [小组联调与提交清单](docs/submission.md)

- [B 模块运行与演示](docs/algorithm-readme.md)
- [B 模块交付清单](docs/algorithm-submission.md)
