
import type {
  UserInfo,
  TrainingData,
  TrainingRecord,
  TrainingPlan,
  PoseData,
  TrainingReport,
  TrainingUpdate
} from '../types'

// 模拟用户
export const mockUser: UserInfo = {
  id: 1,
  name: 'FitVision 用户',
  age: 20,
  height_cm: 170,
  weight_kg: 65
}

// 模拟训练计划
export const mockPlans: TrainingPlan[] = [
  {
    id: 1,
    user_id: 1,
    exercise: 'squat',
    target_reps: 10,
    target_score: 85
  }
]

// 模拟 B 模块实时分析结果
export const mockTraining: TrainingData = {
  exercise: 'squat',
  phase: 'down',
  count: 3,
  score: 88,
  tips: ['模拟姿态纠正提示'],

  rep_completed: false,
  rep_score: null,
  rep_index: null,

  ready: true,
  reason: '',

  metrics: {
    knee_angle: 104.2,
    left_knee_angle: 104.2,
    right_knee_angle: 106.1,
    knee_difference: 1.9,
    torso_lean_degrees: 8.4
  },

  issues: [],
  frame_id: 42,
  timestamp: Date.now(),
  paused: false
}

// 模拟姿态识别数据
export const mockPose: PoseData = {
  timestamp: mockTraining.timestamp,
  frame_width: 640,
  frame_height: 480,
  detected: false,
  body_complete: false,
  landmarks: {}
}

// 模拟 WebSocket 实时消息
export const mockUpdate: TrainingUpdate = {
  type: 'training_update',
  training_id: 'mock-run-001',
  frame_id: mockTraining.frame_id,
  timestamp: mockTraining.timestamp,
  pose: mockPose,
  analysis: mockTraining,
  image_jpeg_base64: ''
}

// 模拟历史训练记录
export const mockRecords: TrainingRecord[] = [
  {
    id: 1,
    user_id: 1,
    exercise: 'squat',
    started_at: new Date('2026-11-28T15:00:00').getTime(),
    ended_at: new Date('2026-11-28T15:05:00').getTime(),
    reps: 10,
    score: 82,
    tips: ['模拟纠正建议']
  },
  {
    id: 2,
    user_id: 1,
    exercise: 'pushup',
    started_at: new Date('2026-11-29T15:00:00').getTime(),
    ended_at: new Date('2026-11-29T15:04:00').getTime(),
    reps: 8,
    score: 85,
    tips: []
  },
  {
    id: 3,
    user_id: 1,
    exercise: 'lunge',
    started_at: new Date('2026-11-30T15:00:00').getTime(),
    ended_at: new Date('2026-11-30T15:06:00').getTime(),
    reps: 10,
    score: 90,
    tips: []
  },
  {
    id: 4,
    user_id: 1,
    exercise: 'squat',
    started_at: new Date('2026-12-01T15:00:00').getTime(),
    ended_at: new Date('2026-12-01T15:07:00').getTime(),
    reps: 10,
    score: 92,
    tips: []
  }
]

// 模拟完整训练报告
export const mockReport: TrainingReport = {
  training_id: 'mock-run-001',
  user_id: 1,
  exercise: 'squat',
  started_at: Date.now() - 60000,
  ended_at: Date.now(),
  reps: 5,
  score: 88,
  tips: ['模拟训练总结'],
  duration_ms: 60000,
  frames: 1800,
  valid_frames: 1650,
  rep_scores: [82, 85, 88, 91, 94],
  reps_detail: []
}

