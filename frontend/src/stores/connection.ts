import { ref, computed } from 'vue'

import { IS_MOCK_MODE } from '../config/runtime'

import type { SocketStatus } from '../api/trainingSocket'

export const connectionStatus = ref<SocketStatus>(
  'disconnected'
)

export function setConnectionStatus(
  status: SocketStatus
) {
  connectionStatus.value = status
}

export const connectionText = computed(() => {
  if (IS_MOCK_MODE) {
    return '模拟模式'
  }

  switch (connectionStatus.value) {
    case 'connecting':
      return '正在连接'

    case 'connected':
      return '后端已连接'

    case 'error':
      return '连接异常'

    default:
      return '实时服务未连接'
  }
})

export const connectionColor = computed(() => {
  if (IS_MOCK_MODE) {
    return '#60a5fa'
  }

  switch (connectionStatus.value) {
    case 'connecting':
      return '#fbbf24'

    case 'connected':
      return '#2dd4bf'

    case 'error':
      return '#f87171'

    default:
      return '#94a3b8'
  }
})