import { get, post, put, del } from './http'
import type { TrainingPlan } from '../types'

// 创建训练计划的数据
export type CreatePlanInput = Omit<TrainingPlan, 'id'>

// 修改训练计划的数据
export type UpdatePlanInput = Partial<
  Omit<TrainingPlan, 'id' | 'user_id'>
>

// 查询用户的训练计划
export function getPlans(userId: number) {
  return get<TrainingPlan[]>(
    `/plans?user_id=${userId}`
  )
}

// 创建训练计划
export function createPlan(data: CreatePlanInput) {
  return post<TrainingPlan>('/plans', data)
}

// 修改训练计划
export function updatePlan(
  planId: number,
  data: UpdatePlanInput
) {
  return put<TrainingPlan>(
    `/plans/${planId}`,
    data
  )
}

// 删除训练计划
export function deletePlan(planId: number) {
  return del<void>(`/plans/${planId}`)
}