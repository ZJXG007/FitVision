<script setup lang="ts">
import {
  ref,
  watch,
  onMounted,
  onUnmounted
} from 'vue'

import { Video } from 'lucide-vue-next'

import PoseCanvas from './PoseCanvas.vue'

import type {
  SyncedFrame
} from '../../utils/frameSync'

const props = defineProps<{
  frame: SyncedFrame | null
}>()

const containerRef = ref<HTMLDivElement | null>(null)
const canvasRef = ref<HTMLCanvasElement | null>(null)

let resizeObserver: ResizeObserver | null = null

// 绘制 JPEG 画面
function drawImage() {
  const canvas = canvasRef.value
  const container = containerRef.value

  if (!canvas || !container) return

  const ctx = canvas.getContext('2d')

  if (!ctx) return

  const width = container.clientWidth
  const height = container.clientHeight

  if (width === 0 || height === 0) return

  const dpr = window.devicePixelRatio || 1

  canvas.width = Math.round(width * dpr)
  canvas.height = Math.round(height * dpr)

  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)

  ctx.clearRect(0, 0, width, height)

  // 填充背景
  ctx.fillStyle = '#020617'
  ctx.fillRect(0, 0, width, height)

  if (!props.frame) return

  const image = props.frame.image

  const imageWidth = image.naturalWidth
  const imageHeight = image.naturalHeight

  if (!imageWidth || !imageHeight) return

  // 保持原始画面比例
  const scale = Math.min(
    width / imageWidth,
    height / imageHeight
  )

  const drawWidth = imageWidth * scale
  const drawHeight = imageHeight * scale

  const offsetX = (width - drawWidth) / 2
  const offsetY = (height - drawHeight) / 2

  // 不进行水平镜像
  ctx.drawImage(
    image,
    offsetX,
    offsetY,
    drawWidth,
    drawHeight
  )
}

// 新帧到达后重新绘制
watch(
  () => props.frame,
  () => drawImage(),
  { flush: 'post' }
)

onMounted(() => {
  drawImage()

  if (containerRef.value) {
    resizeObserver = new ResizeObserver(() => {
      drawImage()
    })

    resizeObserver.observe(containerRef.value)
  }
})

onUnmounted(() => {
  resizeObserver?.disconnect()
  resizeObserver = null
})
</script>

<template>
  <div
    ref="containerRef"
    class="camera-view"
  >
    <!-- JPEG 画面层 -->
    <canvas
      ref="canvasRef"
      class="image-layer"
    ></canvas>

    <!-- 骨骼绘制层 -->
    <PoseCanvas
      v-if="frame"
      :pose="frame.pose"
    />

    <!-- 无画面时的占位提示 -->
    <div
      v-if="!frame"
      class="camera-placeholder"
    >
      <Video :size="48" />

      <h3>等待视频画面</h3>

      <p>等待后端发送训练数据</p>
    </div>

    <!-- 调试信息 -->
    <div
      v-if="frame"
      class="frame-info"
    >
      <span class="live-dot"></span>

      LIVE

      <span class="frame-number">
        Frame #{{ frame.frameId }}
      </span>
    </div>
  </div>
</template>

<style scoped>
.camera-view {
  position: relative;
  width: 100%;
  aspect-ratio: 4 / 3;
  overflow: hidden;
  border-radius: 12px;
  background: #020617;
  border: 1px solid #263449;
}

.image-layer {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  display: block;
}

.camera-placeholder {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #64748b;
  gap: 12px;
}

.camera-placeholder h3 {
  margin: 0;
  color: #94a3b8;
  font-size: 18px;
}

.camera-placeholder p {
  margin: 0;
  font-size: 14px;
}

.frame-info {
  position: absolute;
  top: 12px;
  left: 12px;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 8px;
  background: rgba(0, 0, 0, 0.65);
  color: #2dd4bf;
  font-size: 12px;
  font-weight: 600;
}

.live-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #2dd4bf;
  box-shadow: 0 0 8px #2dd4bf;
}

.frame-number {
  color: #cbd5e1;
  margin-left: 4px;
}
</style>