import type {
  TrainingUpdate,
  PoseData,
  TrainingData
} from '../types'

// 解码完成后的完整训练帧
export interface SyncedFrame {
  trainingId: string
  frameId: number
  timestamp: number
  image: HTMLImageElement
  pose: PoseData
  analysis: TrainingData
}

// JPEG Base64 转换为图片地址
export function createImageUrl(base64: string): string {
  if (!base64) {
    return ''
  }

  if (base64.startsWith('data:image/')) {
    return base64
  }

  return `data:image/jpeg;base64,${base64}`
}

// 解码图片
export async function decodeImage(
  base64: string
): Promise<HTMLImageElement> {
  const url = createImageUrl(base64)

  if (!url) {
    throw new Error('JPEG 图片数据为空')
  }

  const image = new Image()
  image.src = url

  await image.decode()

  return image
}

// 同帧同步管理器
export class FrameSynchronizer {
  private latestFrameId = -1
  private trainingId: string | null = null
  private generation = 0

  // 接收并解码完整训练帧
  async process(
    update: TrainingUpdate
  ): Promise<SyncedFrame | null> {
    // 第一次接收训练数据
    if (this.trainingId === null) {
      this.trainingId = update.training_id
    }

    // 拒绝其他训练会话的数据
    if (update.training_id !== this.trainingId) {
      return null
    }

    // 忽略重复帧或旧帧
    if (update.frame_id <= this.latestFrameId) {
      return null
    }

    const generation = this.generation

    // 等待 JPEG 解码完成
    const image = await decodeImage(
      update.image_jpeg_base64
    )

    // 如果训练已经重置，忽略旧的解码任务
    if (generation !== this.generation) {
      return null
    }

    // 防止旧帧在解码后覆盖新帧
    if (update.frame_id <= this.latestFrameId) {
      return null
    }

    this.latestFrameId = update.frame_id

    // 将同一条消息的数据整体返回
    return {
      trainingId: update.training_id,
      frameId: update.frame_id,
      timestamp: update.timestamp,
      image,
      pose: update.pose,
      analysis: update.analysis
    }
  }

  // 获取当前已处理的帧编号
  getLatestFrameId(): number {
    return this.latestFrameId
  }

  // 开始新训练或结束训练时重置
  reset(): void {
    this.generation++
    this.latestFrameId = -1
    this.trainingId = null
  }
}