import { reactive } from 'vue'

import { addRecord } from './history'

import { IS_MOCK_MODE } from '../config/runtime'

import type {
  ExerciseType,
  ExercisePhase,
  TrainingState,
  TrainingRecord,
  TrainingData,
  TrainingEnded
} from '../types'

// 训练状态数据结构
interface TrainingStore {
  exercise: ExerciseType
  status: TrainingState
  phase: ExercisePhase

  count: number
  score: number
  elapsedMs: number

  startedAt: number
  endedAt: number

  tips: string[]
  repScores: number[]

  lastResult: TrainingRecord | null
  resultSaved: boolean

  // 真实训练新增字段
  trainingId: string | null
  sessionId: number | null

  frameId: number
  timestamp: number

  ready: boolean
  reason: string

  metrics: Record<string, number | string | null>
  issues: string[]

  lastRepIndex: number
  errorMessage: string
}

// 全局响应式训练状态
export const trainingStore = reactive<TrainingStore>({
  exercise: 'squat',
  status: 'idle',
  phase: 'up',

  count: 0,
  score: 0,
  elapsedMs: 0,

  startedAt: 0,
  endedAt: 0,

  tips: [],
  repScores: [],

  lastResult: null,
  resultSaved: false,

  trainingId: null,
  sessionId: null,

  frameId: -1,
  timestamp: 0,

  ready: false,
  reason: '',

  metrics: {},
  issues: [],

  lastRepIndex: -1,
  errorMessage: ''
})

// 选择训练动作
export function selectExercise(
  exercise: ExerciseType
): boolean {
  if (
    trainingStore.status === 'running' ||
    trainingStore.status === 'paused'
  ) {
    return false
  }

  trainingStore.exercise = exercise

  return true
}

// 重置训练状态
export function resetTraining(): void {
  trainingStore.status = 'idle'
  trainingStore.phase = 'up'

  trainingStore.count = 0
  trainingStore.score = 0
  trainingStore.elapsedMs = 0

  trainingStore.startedAt = 0
  trainingStore.endedAt = 0

  trainingStore.tips = []
  trainingStore.repScores = []

  trainingStore.lastResult = null
  trainingStore.resultSaved = false

  trainingStore.trainingId = null
  trainingStore.sessionId = null

  trainingStore.frameId = -1
  trainingStore.timestamp = 0

  trainingStore.ready = false
  trainingStore.reason = ''

  trainingStore.metrics = {}
  trainingStore.issues = []

  trainingStore.lastRepIndex = -1
  trainingStore.errorMessage = ''
}

// 开始训练
export function startTraining(): void {
  if (
    trainingStore.status === 'running' ||
    trainingStore.status === 'paused'
  ) {
    return
  }

  resetTraining()

  trainingStore.startedAt = Date.now()
  trainingStore.status = 'running'
}

// 暂停训练
export function pauseTraining(): void {
  if (trainingStore.status === 'running') {
    trainingStore.status = 'paused'
  }
}

// 继续训练
export function resumeTraining(): void {
  if (trainingStore.status === 'paused') {
    trainingStore.status = 'running'
  }
}

// 更新真实训练分析数据
export function applyTrainingAnalysis(
  trainingId: string,
  frameId: number,
  timestamp: number,
  analysis: TrainingData
): boolean {
  // 仅真实模式使用
  if (IS_MOCK_MODE) {
    return false
  }

  if (
    trainingStore.status !== 'running' &&
    trainingStore.status !== 'paused'
  ) {
    return false
  }

  // 绑定当前训练会话
  if (trainingStore.trainingId === null) {
    trainingStore.trainingId = trainingId
  }

  // 防止其他训练会话的数据混入
  if (trainingStore.trainingId !== trainingId) {
    return false
  }

  // 防止重复帧和旧帧
  if (frameId <= trainingStore.frameId) {
    return false
  }

  trainingStore.frameId = frameId
  trainingStore.timestamp = timestamp

  trainingStore.phase = analysis.phase
  trainingStore.count = analysis.count
  trainingStore.score = analysis.score

  trainingStore.tips = [...analysis.tips]

  trainingStore.ready = analysis.ready
  trainingStore.reason = analysis.reason

  trainingStore.metrics = {
    ...analysis.metrics
  }

  trainingStore.issues = [
    ...analysis.issues
  ]

  // 记录每次动作的评分，避免重复记录
  if (
    analysis.rep_completed &&
    analysis.rep_score !== null &&
    analysis.rep_index !== null &&
    analysis.rep_index > trainingStore.lastRepIndex
  ) {
    trainingStore.repScores.push(
      analysis.rep_score
    )

    trainingStore.lastRepIndex =
      analysis.rep_index
  }

  return true
}

// 设置错误信息
export function setTrainingError(
  message: string
): void {
  trainingStore.errorMessage = message
}

// 清除错误信息
export function clearTrainingError(): void {
  trainingStore.errorMessage = ''
}

// 结束模拟训练
export function finishTraining():
  TrainingRecord | null {
  // 真实模式禁止前端生成模拟记录
  if (!IS_MOCK_MODE) {
    return null
  }

  if (
    trainingStore.status !== 'running' &&
    trainingStore.status !== 'paused'
  ) {
    return null
  }

  trainingStore.endedAt = Date.now()
  trainingStore.status = 'finished'

  const result: TrainingRecord = {
    id: Date.now(),
    user_id: 1,

    exercise: trainingStore.exercise,

    started_at: trainingStore.startedAt,
    ended_at: trainingStore.endedAt,

    reps: trainingStore.count,
    score: trainingStore.score,

    tips: [...trainingStore.tips]
  }

  trainingStore.lastResult = result
  trainingStore.sessionId = result.id

  // 只有模拟模式写入 localStorage
  trainingStore.resultSaved = addRecord(result)

  return result
}

// 接收真实训练结束消息
export function finishRealTraining(
  message: TrainingEnded
): TrainingRecord | null {
  if (IS_MOCK_MODE) {
    return null
  }

  if (
    trainingStore.status !== 'running' &&
    trainingStore.status !== 'paused'
  ) {
    return null
  }

  if (
    trainingStore.trainingId !== null &&
    trainingStore.trainingId !== message.training_id
  ) {
    return null
  }

  const session = message.session

  trainingStore.trainingId =
    message.training_id

  trainingStore.sessionId = session.id

  trainingStore.status = 'finished'

  trainingStore.startedAt = session.started_at
  trainingStore.endedAt = session.ended_at

  trainingStore.count = session.reps
  trainingStore.score = session.score

  trainingStore.tips = [...session.tips]

  trainingStore.lastResult = {
    ...session,
    tips: [...session.tips]
  }

  // 后端已返回训练记录，前端不重复保存
  // 后续通过 GET 接口验证数据库记录
  trainingStore.resultSaved = false

  return trainingStore.lastResult
}
// 单独收集后端单次动作评分事件
export function collectRepScore(
  trainingId: string,
  analysis: TrainingData
): void {
  if (IS_MOCK_MODE) return

  if (
    trainingStore.status !== 'running' &&
    trainingStore.status !== 'paused'
  ) {
    return
  }

  if (trainingStore.trainingId === null) {
    trainingStore.trainingId = trainingId
  }

  if (trainingStore.trainingId !== trainingId) {
    return
  }

  if (
    analysis.rep_completed &&
    analysis.rep_score !== null &&
    analysis.rep_index !== null &&
    analysis.rep_index > trainingStore.lastRepIndex
  ) {
    trainingStore.repScores.push(analysis.rep_score)
    trainingStore.lastRepIndex = analysis.rep_index
  }
}
