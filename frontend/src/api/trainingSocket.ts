import type {
  TrainingCommand,
  TrainingUpdate,
  TrainingEnded,
  TrainingError
} from '../types'

// WebSocket 连接状态
export type SocketStatus =
  | 'disconnected'
  | 'connecting'
  | 'connected'
  | 'error'

// 消息处理回调
export interface SocketHandlers {
  onStatusChange?: (status: SocketStatus) => void
  onUpdate?: (data: TrainingUpdate) => void
  onEnded?: (data: TrainingEnded) => void
  onError?: (message: string) => void
  onMessage?: (data: unknown) => void
}

// 获取 WebSocket 地址
function getSocketUrl(): string {
  const configuredUrl = import.meta.env.VITE_WS_URL

  if (configuredUrl) {
    return configuredUrl
  }

  const protocol =
    window.location.protocol === 'https:'
      ? 'wss:'
      : 'ws:'

  return `${protocol}//${window.location.host}/ws/training`
}

// WebSocket 通信类
export class TrainingSocket {
  private socket: WebSocket | null = null

  private handlers: SocketHandlers

  constructor(handlers: SocketHandlers = {}) {
    this.handlers = handlers
  }

  // 建立连接
  connect(): void {
    if (
      this.socket &&
      (
        this.socket.readyState === WebSocket.OPEN ||
        this.socket.readyState === WebSocket.CONNECTING
      )
    ) {
      return
    }

    this.handlers.onStatusChange?.('connecting')

    try {
      const socket = new WebSocket(getSocketUrl())
      this.socket = socket

      socket.onopen = () => {
        if (this.socket !== socket) return

        this.handlers.onStatusChange?.('connected')
        console.log('WebSocket 连接成功')
      }

      socket.onmessage = (event) => {
        if (this.socket !== socket) return

        this.handleMessage(event.data)
      }

      socket.onerror = () => {
        if (this.socket !== socket) return

        this.handlers.onStatusChange?.('error')
        this.handlers.onError?.('WebSocket 连接异常')
      }

      socket.onclose = () => {
        if (this.socket !== socket) return

        this.socket = null
        this.handlers.onStatusChange?.('disconnected')

        console.log('WebSocket 连接已关闭')
      }
    } catch (error) {
      this.handlers.onStatusChange?.('error')
      this.handlers.onError?.(
        error instanceof Error
          ? error.message
          : 'WebSocket 创建失败'
      )
    }
  }

  // 处理后端消息
  private handleMessage(raw: unknown): void {
    if (typeof raw !== 'string') {
      this.handlers.onError?.('收到非文本消息')
      return
    }

    let data: unknown

    try {
      data = JSON.parse(raw)
    } catch {
      this.handlers.onError?.('WebSocket 消息解析失败')
      return
    }

    if (
      typeof data !== 'object' ||
      data === null ||
      !('type' in data)
    ) {
      this.handlers.onError?.('WebSocket 消息格式错误')
      return
    }

    switch (data.type) {
      case 'training_update':
        this.handlers.onUpdate?.(
          data as TrainingUpdate
        )
        break

      case 'training_ended':
        this.handlers.onEnded?.(
          data as TrainingEnded
        )
        break

      case 'error': {
        const error = data as TrainingError

        this.handlers.onError?.(
          error.message || '后端发生异常'
        )
        break
      }

      default:
        this.handlers.onMessage?.(data)
        break
    }
  }

  // 发送训练指令
  send(command: TrainingCommand): boolean {
    if (
      !this.socket ||
      this.socket.readyState !== WebSocket.OPEN
    ) {
      this.handlers.onError?.('WebSocket 尚未连接')
      return false
    }

    try {
      this.socket.send(JSON.stringify(command))
      return true
    } catch {
      this.handlers.onError?.('训练指令发送失败')
      return false
    }
  }

  // 判断是否已经连接
  isConnected(): boolean {
    return (
      this.socket?.readyState === WebSocket.OPEN
    )
  }

  // 主动关闭连接
  disconnect(): void {
    const socket = this.socket
    this.socket = null

    if (socket) {
      socket.onopen = null
      socket.onmessage = null
      socket.onerror = null
      socket.onclose = null

      if (
        socket.readyState === WebSocket.OPEN ||
        socket.readyState === WebSocket.CONNECTING
      ) {
        socket.close()
      }
    }

    this.handlers.onStatusChange?.('disconnected')
  }
}