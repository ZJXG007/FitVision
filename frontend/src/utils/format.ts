import type {
  ExerciseType,
  ExercisePhase,
  TrainingState
} from '../types'

export const exerciseNames: Record<ExerciseType, string> = {
  squat: '深蹲',
  pushup: '俯卧撑',
  lunge: '弓步'
}

export const phaseNames: Record<ExercisePhase, string> = {
  up: '上升阶段',
  down: '下降阶段'
}

export const stateNames: Record<TrainingState, string> = {
  idle: '等待开始',
  running: '训练中',
  paused: '已暂停',
  finished: '训练结束'
}

export function formatDate(timestamp: number): string {
  return new Date(timestamp).toLocaleDateString('zh-CN')
}

export function formatDateTime(timestamp: number): string {
  return new Date(timestamp).toLocaleString('zh-CN')
}

export function formatDuration(ms: number): string {
  const totalSeconds = Math.max(0, Math.floor(ms / 1000))
  const minutes = Math.floor(totalSeconds / 60)
  const seconds = totalSeconds % 60

  return `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`
}
