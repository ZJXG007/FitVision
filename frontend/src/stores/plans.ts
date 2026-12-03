import { ref } from 'vue'

import type { TrainingPlan } from '../types'

import { mockPlans } from '../api/mock'

import { IS_MOCK_MODE } from '../config/runtime'

import {
  getPlans,
  createPlan,
  updatePlan,
  deletePlan
} from '../api/plans'

const STORAGE_KEY = 'fitvision_training_plans'

type PlanInput = Omit<TrainingPlan, 'id' | 'user_id'>

function loadLocalPlans(): TrainingPlan[] {
  if (!IS_MOCK_MODE) return []

  try {
    const saved = localStorage.getItem(STORAGE_KEY)

    if (saved !== null) {
      const data = JSON.parse(saved)

      if (Array.isArray(data)) {
        return data
      }
    }
  } catch (error) {
    console.error('读取训练计划失败：', error)
  }

  return mockPlans.map(plan => ({ ...plan }))
}

export const trainingPlans = ref<TrainingPlan[]>(
  loadLocalPlans()
)

export const plansLoading = ref(false)

export const plansSaving = ref(false)

export const plansError = ref('')

function saveLocalPlans(plans: TrainingPlan[]) {
  localStorage.setItem(
    STORAGE_KEY,
    JSON.stringify(plans)
  )

  trainingPlans.value = plans
}

// 查询训练计划
export async function refreshPlans(userId = 1) {
  if (IS_MOCK_MODE) return

  plansLoading.value = true
  plansError.value = ''

  try {
    const data = await getPlans(userId)

    if (!Array.isArray(data)) {
      throw new Error('训练计划返回格式错误')
    }

    trainingPlans.value = data
  } catch (error) {
    plansError.value =
      error instanceof Error
        ? error.message
        : '获取训练计划失败'
  } finally {
    plansLoading.value = false
  }
}

// 新增训练计划
export async function addTrainingPlan(
  input: PlanInput,
  userId = 1
): Promise<boolean> {
  if (plansSaving.value) return false

  plansSaving.value = true
  plansError.value = ''

  try {
    if (IS_MOCK_MODE) {
      const plan: TrainingPlan = {
        id: Date.now(),
        user_id: userId,
        ...input
      }

      saveLocalPlans([
        ...trainingPlans.value,
        plan
      ])
    } else {
      const plan = await createPlan({
        user_id: userId,
        ...input
      })

      trainingPlans.value.push(plan)
    }

    return true
  } catch (error) {
    plansError.value =
      error instanceof Error
        ? error.message
        : '新增训练计划失败'

    return false
  } finally {
    plansSaving.value = false
  }
}

// 修改训练计划
export async function editTrainingPlan(
  id: number,
  input: PlanInput
): Promise<boolean> {
  if (plansSaving.value) return false

  plansSaving.value = true
  plansError.value = ''

  try {
    if (IS_MOCK_MODE) {
      saveLocalPlans(
        trainingPlans.value.map(plan =>
          plan.id === id
            ? { ...plan, ...input }
            : plan
        )
      )
    } else {
      const updated = await updatePlan(id, input)

      trainingPlans.value =
        trainingPlans.value.map(plan =>
          plan.id === id ? updated : plan
        )
    }

    return true
  } catch (error) {
    plansError.value =
      error instanceof Error
        ? error.message
        : '修改训练计划失败'

    return false
  } finally {
    plansSaving.value = false
  }
}

// 删除训练计划
export async function removeTrainingPlan(
  id: number
): Promise<boolean> {
  if (plansSaving.value) return false

  plansSaving.value = true
  plansError.value = ''

  try {
    if (IS_MOCK_MODE) {
      saveLocalPlans(
        trainingPlans.value.filter(
          plan => plan.id !== id
        )
      )
    } else {
      await deletePlan(id)

      trainingPlans.value =
        trainingPlans.value.filter(
          plan => plan.id !== id
        )
    }

    return true
  } catch (error) {
    plansError.value =
      error instanceof Error
        ? error.message
        : '删除训练计划失败'

    return false
  } finally {
    plansSaving.value = false
  }
}