import { get, del } from './http'
import type { TrainingRecord } from '../types'

// 查询指定用户的全部训练记录
export function getSessions(userId: number) {
  return get<TrainingRecord[]>(
    `/sessions?user_id=${userId}`
  )
}

// 查询单次训练结果
export function getSession(sessionId: number) {
  return get<TrainingRecord>(
    `/sessions/${sessionId}`
  )
}

// 删除指定训练记录
export function deleteSession(sessionId: number) {
  return del<void>(
    `/sessions/${sessionId}`
  )
}