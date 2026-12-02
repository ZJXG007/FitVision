# FitVision 后端运行说明

在仓库根目录运行：

```powershell
python -m pip install -r requirements.txt
python -m backend.app
```

REST API 默认监听 `http://127.0.0.1:5000`；WebSocket 地址为 `ws://127.0.0.1:5000/ws/training`。先创建用户，再发送 `start`。接口消息格式见 `docs/backend-interface.md`。

运行测试：

```powershell
python -m unittest -v backend.test_app backend.test_training_session backend.test_training_ws
```

实时训练需要 B 的 `analysis/` 代码位于仓库根目录，并需要 A 模块和摄像头可用。当前 B 分支只有压缩包，因此可先运行 REST API 和模拟 WebSocket 测试。
