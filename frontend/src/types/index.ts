
// ==================== 基础类型 ====================

// 支持的三种训练动作
export type ExerciseType = 'squat' | 'pushup' | 'lunge'

// 动作阶段
export type ExercisePhase = 'up' | 'down'

// 前端训练状态
export type TrainingState =
  | 'idle'
  | 'running'
  | 'paused'
  | 'finished'

// ==================== 用户信息 ====================

export interface UserInfo {
  id: number
  name: string
  age: number
  height_cm: number
  weight_kg: number
}

// ==================== 训练计划 ====================

export interface TrainingPlan {
  id: number
  user_id: number
  exercise: ExerciseType
  target_reps: number
  target_score: number
}

// ==================== 人体关键点 ====================

export interface Landmark {
  x: number | null
  y: number | null
  z: number | null
  visibility: number
  valid: boolean
}

export interface PoseData {
  timestamp: number
  frame_width: number
  frame_height: number
  detected: boolean
  body_complete: boolean
  landmarks: Record<string, Landmark>
}

// ==================== B 模块分析结果 ====================

export interface TrainingData {
  exercise: ExerciseType
  phase: ExercisePhase
  count: number
  score: number
  tips: string[]

  rep_completed: boolean
  rep_score: number | null
  rep_index: number | null

  ready: boolean
  reason: string

  metrics: Record<string, number | string | null>
  issues: string[]

  frame_id: number
  timestamp: number
  paused: boolean
}

// ==================== 历史训练记录 ====================

export interface TrainingRecord {
  id: number
  training_id?: string
  user_id: number
  exercise: ExerciseType
  started_at: number
  ended_at: number
  reps: number
  score: number
  tips: string[]
}

// ==================== 单次动作详情 ====================

export interface RepDetail {
  index: number
  timestamp: number
  score: number
  lowest_angle: number | null
  metrics: Record<string, number | string | null>
  tips: string[]
}

// ==================== 完整训练报告 ====================

export interface TrainingReport {
  training_id: string
  user_id: number
  exercise: ExerciseType
  started_at: number
  ended_at: number
  reps: number
  score: number
  tips: string[]

  duration_ms: number
  frames: number
  valid_frames: number
  rep_scores: number[]
  reps_detail: RepDetail[]
}

// ==================== WebSocket 实时消息 ====================

export interface TrainingUpdate {
  type: 'training_update'
  training_id: string
  frame_id: number
  timestamp: number
  pose: PoseData
  analysis: TrainingData
}

// ==================== WebSocket 控制消息 ====================

export type TrainingCommand =
  | {
      type: 'start'
      user_id: number
      exercise: ExerciseType
    }
  | { type: 'pause' }
  | { type: 'resume' }
  | { type: 'end' }

// ==================== WebSocket 结束消息 ====================

export interface TrainingEnded {
  type: 'training_ended'
  session_id: number
  reps: number
  score: number
  report?: TrainingReport
}

// ==================== WebSocket 错误消息 ====================

export interface TrainingError {
  type: 'error'
  code: string
  message: string
}
