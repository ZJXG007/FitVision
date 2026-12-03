
<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch } from 'vue'
import type { PoseData } from '../../types'

const props = defineProps<{
  pose: PoseData
}>()

const canvasRef = ref<HTMLCanvasElement | null>(null)

// 骨骼连接关系
const connections: [string, string][] = [
  ['nose', 'left_shoulder'],
  ['nose', 'right_shoulder'],

  ['left_shoulder', 'right_shoulder'],

  ['left_shoulder', 'left_elbow'],
  ['left_elbow', 'left_wrist'],

  ['right_shoulder', 'right_elbow'],
  ['right_elbow', 'right_wrist'],

  ['left_shoulder', 'left_hip'],
  ['right_shoulder', 'right_hip'],

  ['left_hip', 'right_hip'],

  ['left_hip', 'left_knee'],
  ['left_knee', 'left_ankle'],

  ['right_hip', 'right_knee'],
  ['right_knee', 'right_ankle']
]

function draw() {
  const canvas = canvasRef.value

  if (!canvas) return

  const ctx = canvas.getContext('2d')

  if (!ctx) return

  const width = canvas.clientWidth
  const height = canvas.clientHeight
  const dpr = window.devicePixelRatio || 1

  canvas.width = Math.round(width * dpr)
  canvas.height = Math.round(height * dpr)

  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  ctx.clearRect(0, 0, width, height)

  if (!props.pose.detected) return

  const landmarks = props.pose.landmarks

  // 保持原始画面宽高比
  const frameWidth = props.pose.frame_width || 640
  const frameHeight = props.pose.frame_height || 480

  const scale = Math.min(
    width / frameWidth,
    height / frameHeight
  )

  const drawWidth = frameWidth * scale
  const drawHeight = frameHeight * scale

  const offsetX = (width - drawWidth) / 2
  const offsetY = (height - drawHeight) / 2

  ctx.strokeStyle = '#2dd4bf'
  ctx.lineWidth = 3
  ctx.lineCap = 'round'

  // 绘制骨骼连线
  for (const [start, end] of connections) {
    const a = landmarks[start]
    const b = landmarks[end]

    if (!a || !b || !a.valid || !b.valid) {
      continue
    }

    if (
      a.x === null || a.y === null ||
      b.x === null || b.y === null
    ) {
      continue
    }

    ctx.beginPath()

    ctx.moveTo(
      offsetX + a.x * drawWidth,
      offsetY + a.y * drawHeight
    )

    ctx.lineTo(
      offsetX + b.x * drawWidth,
      offsetY + b.y * drawHeight
    )

    ctx.stroke()
  }

  // 绘制关键点
  for (const point of Object.values(landmarks)) {
    if (
      !point.valid ||
      point.x === null ||
      point.y === null
    ) {
      continue
    }

    ctx.beginPath()

    ctx.arc(
      offsetX + point.x * drawWidth,
      offsetY + point.y * drawHeight,
      5,
      0,
      Math.PI * 2
    )

    ctx.fillStyle = '#67e8f9'
    ctx.fill()

    ctx.strokeStyle = '#0b1120'
    ctx.lineWidth = 1.5
    ctx.stroke()
  }
}

let observer: ResizeObserver | null = null

onMounted(() => {
  draw()

  if (canvasRef.value) {
    observer = new ResizeObserver(draw)
    observer.observe(canvasRef.value)
  }
})

watch(
  () => props.pose,
  draw,
  { deep: true }
)

onUnmounted(() => {
  observer?.disconnect()
})
</script>

<template>
  <canvas
    ref="canvasRef"
    class="pose-canvas"
  />
</template>

<style scoped>
.pose-canvas {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
}
</style>
