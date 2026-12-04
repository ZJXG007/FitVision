# B 模块测试报告

## 测试环境

- 日期：2026-12-04
- 运行方式：Python `unittest`
- 测试输入：按 A 接口构造的合成姿态帧，以及非正方形画面坐标测试

## 测试覆盖

| 测试类别 | 内容 | 预期 |
| --- | --- | --- |
| 关节角 | 直角、非正方形画面、无效关键点、竖直方向 | 角度准确，异常不产生 NaN |
| 深蹲 | 完整重复、半程不计数、前倾纠正、突跳过滤、过深提示、重复计数防护 | 次数、稳健评分和提示一致 |
| 俯卧撑 | 完整重复、身体不直、关节阶段 | 次数和提示正确 |
| 弓步 | 两侧必须均站起、前腿识别 | 不提前计数 |
| 分析器 | 暂停、恢复、汇总字段、稳健明细、汇总提示、非法动作 | 状态与 C 接口正确 |
| 动作提示 | 合成深蹲/俯卧撑/弓步分类 | 三类均可识别 |

执行命令：

```powershell
python -m unittest discover -s tests -v
```

## 实测结果

2026-12-04 在当前工作区执行，**22 项测试全部通过**；
`compileall` 语法检查通过：

```text
test_frame_result_is_strict_json_and_reports_missing_joints ... ok
test_pause_does_not_count_or_advance_frames ... ok
test_report_contains_rep_metrics ... ok
test_session_payload_matches_c_backend_contract ... ok
test_session_tips_use_completed_rep_findings_not_transient_shallow ... ok
test_unsupported_exercise_is_rejected ... ok
test_invalid_landmark_returns_none ... ok
test_non_square_frame_uses_pixel_coordinates ... ok
test_right_angle ... ok
test_upright_lean_is_zero ... ok
test_brief_up_spike_does_not_create_duplicate_count ... ok
test_classifier_distinguishes_three_synthetic_poses ... ok
test_isolated_angle_spike_is_filtered_from_rep_score ... ok
test_keypoint_dropout_requires_reliable_up_confirmation ... ok
test_lunge_requires_both_legs_to_return_up ... ok
test_partial_squat_is_not_counted ... ok
test_pushup_counts_and_flags_broken_body_line ... ok
test_pushup_uses_one_visible_body_side_as_fallback ... ok
test_reached_depth_does_not_keep_transient_shallow_tip ... ok
test_squat_correction_for_forward_lean ... ok
test_squat_counts_only_full_repetition ... ok
test_sustained_overdeep_squat_has_consistent_correction ... ok

Ran 22 tests
OK
compileall: OK
```

使用真实采集的 ID=3 深蹲日志进行 924 帧重放：

```text
修正后次数：3
稳健评分：89、62、30
综合评分：60
第一次完成帧：276，帧 250/273 不再分别计数
第 1 次过滤单帧突跳：1 个
第 2、3 次低位有效帧不足，标记 POSE_DATA_INSUFFICIENT
提示：双腿屈曲不一致、下蹲过深、调整取景
```

每次动作均输出 `lowest_frame_id`、`lowest_timestamp`、
`score_components`、`score_penalty`、`issues` 和
`filtered_jump_count`、`valid_depth_frames`、`data_reliable`，
可直接用于录像复盘。

`build_session_payload()` 的字段和类型已逐项对齐 C 的
`POST /api/sessions` 校验：`training_id` 非空字符串、`user_id` 正整数、
`exercise` 在三种动作内、开始/结束时间为整数毫秒、`reps` 非负整数、
`score` 数值、`tips` 列表。

当前机器未安装 C 使用的 Flask，且现有 MediaPipe 1.1.0 与 A 固定的
MediaPipe 0.10.21 `mp.solutions` 接口不一致，因此本次没有执行真实摄像头
和 Flask 数据库端到端测试。A/C 联调时应使用 A 的 Python 3.11 虚拟环境及
各自 `requirements.txt`。

为了独立验证 B 的运行结果，已提供 `demos/demo_synthetic.py`。它使用 A 格式的
合成关键点驱动真实 B 分析器，不依赖 MediaPipe 或摄像头，可直接查看动作
计数、阶段、评分、纠错和最终 JSON 报告。

## 已知边界

- MediaPipe 单摄像头仅能提供二维主要视角，极端遮挡或侧后视角会影响角度。
- 腿部和手臂左右完全重叠时，对称性判断会自动降低权重或跳过。
- 弓步动作类型建议由训练页面选择；`classify_exercise` 只能作为单帧辅助提示。
- 评分阈值基于人体尺度归一化后合成姿态和常见正面/侧面训练角度，正式演示前需要用真实摄像头做一次阈值验收。
