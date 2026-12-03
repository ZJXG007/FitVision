export type AppMode = 'mock' | 'real'

// 获取当前运行模式
const configuredMode = import.meta.env.VITE_APP_MODE

export const APP_MODE: AppMode =
  configuredMode === 'real' ? 'real' : 'mock'

// 是否为模拟模式
export const IS_MOCK_MODE = APP_MODE === 'mock'

// 是否为真实模式
export const IS_REAL_MODE = APP_MODE === 'real'

// 当前模式名称
export const MODE_NAME = IS_MOCK_MODE
  ? '模拟模式'
  : '真实模式'