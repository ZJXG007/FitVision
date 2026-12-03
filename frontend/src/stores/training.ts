import { reactive } from 'vue'
import { addRecord } from './history'

import type {
  ExerciseType,
  ExercisePhase,
  TrainingState,
  TrainingRecord
} from '../types'

// 全局训练状态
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
}

// 初始化响应式状态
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
  resultSaved: false
})

// 选择训练动作
export function selectExercise(exercise: ExerciseType) {
  if (
    trainingStore.status === 'running' ||
    trainingStore.status === 'paused'
  ) {
    return false
  }

  trainingStore.exercise = exercise
  return true
}

// 重置训练数据
export function resetTraining() {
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
}

// 开始训练
export function startTraining() {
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
export function pauseTraining() {
  if (trainingStore.status === 'running') {
    trainingStore.status = 'paused'
  }
}

// 继续训练
export function resumeTraining() {
  if (trainingStore.status === 'paused') {
    trainingStore.status = 'running'
  }
}

// 结束训练并保存记录
export function finishTraining(): TrainingRecord | null {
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

  // 保存当前训练结果
  trainingStore.lastResult = result

  // 保存历史记录，并记录保存是否成功
  trainingStore.resultSaved = addRecord(result)

  return result
}
