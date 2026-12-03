import { ref } from 'vue'

import type { TrainingRecord } from '../types'

import { mockRecords } from '../api/mock'

import { IS_MOCK_MODE } from '../config/runtime'

import {
  getSessions,
  deleteSession
} from '../api/sessions'

const STORAGE_KEY = 'fitvision_training_records'

// 读取本地模拟记录
function loadRecords(): TrainingRecord[] {
  if (!IS_MOCK_MODE) {
    return []
  }

  try {
    const saved = localStorage.getItem(STORAGE_KEY)

    if (saved !== null) {
      const parsed = JSON.parse(saved)

      if (Array.isArray(parsed)) {
        return parsed
      }
    }
  } catch (error) {
    console.error('读取训练记录失败：', error)
  }

  return mockRecords.map(record => ({
    ...record,
    tips: [...record.tips]
  }))
}

export const historyRecords = ref<TrainingRecord[]>(
  loadRecords()
)

export const historyLoading = ref(false)

export const historyError = ref('')

let requestVersion = 0

// 从后端查询历史记录
export async function refreshRecords(
  userId = 1
): Promise<boolean> {
  if (IS_MOCK_MODE) {
    return true
  }

  const version = ++requestVersion

  historyLoading.value = true
  historyError.value = ''

  try {
    const records = await getSessions(userId)

    if (version !== requestVersion) {
      return false
    }

    if (!Array.isArray(records)) {
      throw new Error('历史记录返回格式错误')
    }

    historyRecords.value = records

    return true
  } catch (error) {
    if (version === requestVersion) {
      historyError.value =
        error instanceof Error
          ? error.message
          : '获取历史记录失败'
    }

    return false
  } finally {
    if (version === requestVersion) {
      historyLoading.value = false
    }
  }
}

// 保存模拟记录
export function saveRecords(): boolean {
  if (!IS_MOCK_MODE) return false

  try {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify(historyRecords.value)
    )

    return true
  } catch (error) {
    console.error('保存训练记录失败：', error)

    return false
  }
}

// 新增模拟记录
export function addRecord(
  record: TrainingRecord
): boolean {
  if (!IS_MOCK_MODE) return false

  const exists = historyRecords.value.some(
    item => item.id === record.id
  )

  if (!exists) {
    historyRecords.value.unshift({
      ...record,
      tips: [...record.tips]
    })
  }

  return saveRecords()
}

// 删除记录
export async function deleteRecord(
  id: number
): Promise<boolean> {
  historyError.value = ''

  if (IS_MOCK_MODE) {
    historyRecords.value =
      historyRecords.value.filter(
        record => record.id !== id
      )

    return saveRecords()
  }

  try {
    await deleteSession(id)

    // 防止之前的查询覆盖删除后的数据
    requestVersion++
    historyLoading.value = false

    historyRecords.value =
      historyRecords.value.filter(
        record => record.id !== id
      )

    return true
  } catch (error) {
    historyError.value =
      error instanceof Error
        ? error.message
        : '删除训练记录失败'

    return false
  }
}

// 根据 ID 获取当前记录
export function getRecord(id: number) {
  return historyRecords.value.find(
    record => record.id === id
  )
}

// 清空模拟记录
export function clearRecords(): boolean {
  if (!IS_MOCK_MODE) return false

  historyRecords.value = []

  return saveRecords()
}