
import { ref } from 'vue'
import type { TrainingRecord } from '../types'
import { mockRecords } from '../api/mock'

const STORAGE_KEY = 'fitvision_training_records'

// 读取本地训练记录
function loadRecords(): TrainingRecord[] {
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

// 全局响应式历史记录
export const historyRecords = ref<TrainingRecord[]>(
  loadRecords()
)

// 保存到本地
export function saveRecords(): boolean {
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

// 新增训练记录，防止重复保存
export function addRecord(
  record: TrainingRecord
): boolean {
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

// 删除指定记录
export function deleteRecord(id: number) {
  historyRecords.value =
    historyRecords.value.filter(
      record => record.id !== id
    )

  return saveRecords()
}

// 根据 ID 查找记录
export function getRecord(id: number) {
  return historyRecords.value.find(
    record => record.id === id
  )
}

// 清空历史记录
export function clearRecords() {
  historyRecords.value = []
  return saveRecords()
}
