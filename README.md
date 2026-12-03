# fitvision-B：运动识别与智能评估算法

本模块完成课程设计成员 B 的全部算法任务，输入采用成员 A 的
`vision.main.pose_frames()` 每帧姿态字典，输出兼容成员 C 的实时
WebSocket `analysis` 字段和训练结束 `POST /api/sessions` 数据。

## 已实现功能

- 将 A 的归一化关键点按画面宽高转换为像素坐标后计算关节角，避免非正方形画面造成角度失真。
- 深蹲、俯卧撑、弓步三个独立有限状态机，使用“下沉阈值/回升阈值”双阈值防抖，只统计完整动作。
- 自动次数、动作阶段、最低角度、动作幅度、左右对称性和训练综合评分。
- 实时纠错：深蹲深度不足、身体前倾、双膝内扣；俯卧撑深度不足、身体不直、左右发力不均；弓步深度不足、躯干前倾、前膝前移。
- 可选几何动作提示分类器；正式训练以 C 在 `start` 消息中传入的动作类型为准。
- 暂停/恢复、重置、逐次动作明细、训练汇总报告。

## 目录

```text
fitvision-B/
analysis/
  angles.py             关节角与躯干角度计算
  scoring.py            评分类工具
  recognizer.py         可选动作提示分类
  analyzer.py           统一输出与训练汇总
  movements/
    base.py             通用动作状态机
    squat.py            深蹲
    pushup.py           俯卧撑
    lunge.py            弓步
demos/
  demo_synthetic.py     不依赖摄像头和 MediaPipe 的算法演示
  demo_camera.py        与 A 摄像头模块联动的实时演示
tests/                   unittest 自动化测试
docs/                    B→C 接口、算法设计、测试报告
README.md
requirements.txt
B模块接口交接说明.md
```

## 安装与测试

```powershell
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

B 本身仅依赖 NumPy。实时摄像头演示还需要 A 的
`mediapipe/opencv-contrib-python`。

## 与 A、C 整合

把 `analysis` 文件夹放到团队项目根目录，与 `vision`、`backend` 同级：

```python
from vision.main import pose_frames
from analysis import ExerciseAnalyzer

analyzer = ExerciseAnalyzer("squat")
frames = pose_frames(0)
try:
    for frame, pose in frames:
        analysis = analyzer.analyze(pose)
        # C 将 pose 与 analysis 放入 training_update 发往 D
finally:
    frames.close()
```

新训练开始时：

```python
analyzer = ExerciseAnalyzer(exercise)  # 新建实例即可清零，或 analyzer.reset()
```

暂停和恢复：

```python
analyzer.pause()
analyzer.resume()
```

训练结束后生成 C 可直接写入 SQLite 的数据：

```python
payload = analyzer.build_session_payload(
    training_id="run-001",
    user_id=1,
    started_at=1733100000000,
    ended_at=1733100060000,
)
```

`build_report()` 在同样字段基础上增加 `duration_ms`、`frames`、
`valid_frames`、`rep_scores` 和 `reps_detail`，供 B 模块测试报告和 D 的
结果页使用。

## 实时演示

不安装 MediaPipe、也不连接摄像头，先用合成关键点运行 B 的真实分析器：

```powershell
python -m demos.demo_synthetic --exercise squat
python -m demos.demo_synthetic --exercise pushup
python -m demos.demo_synthetic --exercise lunge
```

窗口会实时显示骨架、动作阶段、次数、评分和纠正建议；关闭后终端输出本组
JSON 报告。无图形界面的环境可运行：

```powershell
python -m demos.demo_synthetic --exercise squat --no-window --json
```

完成 A/C 环境整合后，再运行真实摄像头版：

```powershell
python -m demos.demo_camera --exercise squat
python -m demos.demo_camera --exercise pushup --camera 1
python -m demos.demo_camera --exercise lunge --json
```

按 Q 或 Esc 结束，程序会输出本组训练的 JSON 汇总。

详细接口见 [docs/interface.md](docs/interface.md)，算法说明见
[docs/algorithm-design.md](docs/algorithm-design.md)，测试结论见
[docs/test-report.md](docs/test-report.md)。

需要直接交给组员和项目负责人时，使用
[B模块接口交接说明.md](B模块接口交接说明.md)，其中包含 A→B、B→C/D、
数据库保存、联调顺序和验收检查表。
