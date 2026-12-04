# FitVision

基于 MediaPipe 的 AI 智能健身与运动姿态评估系统。`integration/cd` 分支包含视觉、动作分析、Flask 后端和 Vue 前端，可用于整机联调。

## Windows 整机联调

请使用 **Python 3.11（64 位）**。已验证 `mediapipe==0.10.21` 无法在 Python 3.14 环境安装。以下命令在项目根目录的 PowerShell 中执行：

```powershell
py -3.11 -m venv "$env:USERPROFILE\fitvision-venv"
& "$env:USERPROFILE\fitvision-venv\Scripts\python.exe" -m pip install -r requirements.txt
& "$env:USERPROFILE\fitvision-venv\Scripts\python.exe" -m backend.app
```

后端启动后，另开 PowerShell，在 `frontend` 目录运行：

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev:real
```

前端通常位于 `http://127.0.0.1:5173/`，后端 REST 地址为 `http://127.0.0.1:5000/api`，WebSocket 地址为 `ws://127.0.0.1:5000/ws/training`。真实模式通过 Vite 代理连接后端；后端和前端应在同一台电脑上按默认配置运行。

前端当前以 `user_id=1` 开始训练。先访问 `http://127.0.0.1:5000/api/users/1` 检查用户；新数据库可执行以下命令创建第一个用户，并确认返回的 `id` 为 `1`：

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:5000/api/users -Method Post -ContentType 'application/json' -Body '{"name":"FitVision联调用户","age":20,"height_cm":170,"weight_kg":65}'
```

### 临时评分采集

仅复测时，在启动后端的同一个 PowerShell 窗口先设置采集目录，再运行后端：

```powershell
$env:FITVISION_CAPTURE_DIR = 'D:\FitVision-capture'
& "$env:USERPROFILE\fitvision-venv\Scripts\python.exe" -m backend.app
```

每次新训练以 `training_id` 为文件名前缀，生成 `*-updates.jsonl`（每个 `training_update` 一行，含完整 `pose` 和 `analysis`，无 JPEG）。正常结束后另生成 `*-report.json`（含 `rep_scores`、`reps_detail`）、`*-training-ended.json`、`*-session.json`。四个文件应与同次录屏一起交给 B。旧训练的逐帧数据无法补录；未正常结束的训练可能只有 JSONL。退出采集模式可在启动前运行 `Remove-Item Env:FITVISION_CAPTURE_DIR`。

虚拟环境请放在纯英文路径下，避免 MediaPipe 在 Windows 上读取模型文件失败。如果 Windows 用户目录含中文，请将虚拟环境路径改成有写入权限的英文路径。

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
