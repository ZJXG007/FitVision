# A → B 姿态数据接口

`vision.main.pose_frames(camera_index=0)` 每次返回 `(frame, data)`。frame 为未镜像的 OpenCV BGR 图像。调用方结束迭代时应关闭生成器以释放摄像头。显示骨骼可调用 `draw_skeleton(frame, data)`，它原地修改画面。建议 C 统一持有摄像头，并把同一帧数据传给 B。

- `timestamp` 为 Unix 毫秒时间戳，在读取画面后记录。
- `frame_width`、`frame_height` 为输入图像像素尺寸。
- `detected` 表示模型输出了姿态。未检测到人体时，`landmarks` 为空，`body_complete` 为 false。
- 检测到人体时，`landmarks` 含完整 33 项，名称与编号对应 `mediapipe.solutions.pose.PoseLandmark`，名称为小写，例如 11 对应 `left_shoulder`。
- 每项包含 `x`、`y`、`z`、`visibility` 和 `valid`。x、y 分别按宽、高归一化，原点在画面左上。z 为模型相对深度。低可见度、坐标非有限值或超出画面的点标记为无效，坐标输出 null。
- `body_complete` 是取景检查，要求鼻尖及双侧肩、肘、腕、髋、膝、踝有效。动作判断应另行检查所需关节的 `valid`。
- 有效坐标用指数移动平均平滑。单点失效时清除该点历史，重新识别时从当前值开始。数据每个成功读取且处理完成的帧更新一次，频率随设备变化。
- B 若按二维坐标求角度，应先按画面宽高将坐标转换到相同的像素尺度。
