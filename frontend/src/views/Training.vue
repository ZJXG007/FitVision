<script setup lang="ts">
import {
  ref,
  computed,
  onUnmounted
} from 'vue'

import { useRouter } from 'vue-router'

import {
  Video,
  Play,
  Pause,
  Square,
  Activity,
  Timer,
  Target,
  Info,
  ArrowLeft
} from 'lucide-vue-next'

import PoseCanvas from '../components/training/PoseCanvas.vue'

import type {
  PoseData,
  Landmark
} from '../types'

import {
  trainingStore,
  startTraining,
  pauseTraining,
  resumeTraining,
  finishTraining
} from '../stores/training'

import {
  exerciseNames,
  stateNames,
  phaseNames,
  formatDuration
} from '../utils/format'

const router = useRouter()

const pose = ref<PoseData>({
  timestamp: Date.now(),
  frame_width: 640,
  frame_height: 480,
  detected: false,
  body_complete: false,
  landmarks: {}
})

const exerciseName = computed(() =>
  exerciseNames[trainingStore.exercise]
)

const statusName = computed(() =>
  stateNames[trainingStore.status]
)

const isActive = computed(() =>
  trainingStore.status === 'running' ||
  trainingStore.status === 'paused'
)

let timer: ReturnType<typeof setInterval> | null = null
let lastTick = 0
let nextRepAt = 2000

// 创建模拟关键点
function createPoint(
  x: number,
  y: number
): Landmark {
  return {
    x,
    y,
    z: 0,
    visibility: 0.99,
    valid: true
  }
}

// 创建模拟骨骼数据
function createMockPose(): PoseData {
  const offset =
    Math.sin(trainingStore.elapsedMs / 400) * 0.015

  return {
    timestamp: Date.now(),
    frame_width: 640,
    frame_height: 480,
    detected: true,
    body_complete: true,

    landmarks: {
      nose: createPoint(0.50, 0.16 + offset),

      left_shoulder: createPoint(0.42, 0.29 + offset),
      right_shoulder: createPoint(0.58, 0.29 + offset),

      left_elbow: createPoint(0.36, 0.42 + offset),
      right_elbow: createPoint(0.64, 0.42 + offset),

      left_wrist: createPoint(0.39, 0.53 + offset),
      right_wrist: createPoint(0.61, 0.53 + offset),

      left_hip: createPoint(0.45, 0.53 + offset),
      right_hip: createPoint(0.55, 0.53 + offset),

      left_knee: createPoint(0.42, 0.72),
      right_knee: createPoint(0.58, 0.72),

      left_ankle: createPoint(0.43, 0.90),
      right_ankle: createPoint(0.57, 0.90)
    }
  }
}

// 更新模拟训练数据
function updateMockData() {
  if (trainingStore.status !== 'running') {
    return
  }

  const now = performance.now()

  trainingStore.elapsedMs += now - lastTick
  lastTick = now

  pose.value = createMockPose()

  trainingStore.phase =
    Math.floor(trainingStore.elapsedMs / 1000) % 2 === 0
      ? 'up'
      : 'down'

  // 每两秒生成一次模拟动作完成事件
  if (trainingStore.elapsedMs >= nextRepAt) {
    nextRepAt += 2000

    trainingStore.count++

    const mockScore =
      82 + Math.floor(Math.random() * 14)

    trainingStore.repScores.push(mockScore)

    const total = trainingStore.repScores.reduce(
      (sum, value) => sum + value,
      0
    )

    trainingStore.score = Math.round(
      total / trainingStore.repScores.length
    )

    trainingStore.tips = [
      '模拟动作数据接收成功',
      '当前评分仅用于前端功能测试'
    ]
  }
}

// 清除定时器
function stopTimer() {
  if (timer !== null) {
    clearInterval(timer)
    timer = null
  }
}

// 启动定时器
function startTimer() {
  stopTimer()

  lastTick = performance.now()

  timer = setInterval(updateMockData, 100)
}

// 开始训练
function handleStart() {
  if (isActive.value) return

  startTraining()

  nextRepAt = 2000

  trainingStore.tips = [
    '模拟训练已启动，等待数据更新'
  ]

  pose.value = createMockPose()

  startTimer()
}

// 暂停训练
function handlePause() {
  if (trainingStore.status !== 'running') return

  updateMockData()
  pauseTraining()
  stopTimer()
}

// 继续训练
function handleResume() {
  if (trainingStore.status !== 'paused') return

  resumeTraining()

  nextRepAt =
    (trainingStore.count + 1) * 2000

  startTimer()
}

// 结束训练
function handleEnd() {
  if (!isActive.value) return

  if (trainingStore.status === 'running') {
    updateMockData()
  }

  stopTimer()

  const result = finishTraining()

  if (result) {
    router.push('/result')
  }
}

// 返回动作选择
function goBack() {
  if (isActive.value) return

  router.push('/exercise')
}

// 离开页面时停止模拟数据更新
onUnmounted(() => {
  if (trainingStore.status === 'running') {
    updateMockData()
    pauseTraining()
  }

  stopTimer()
})

// 返回暂停中的训练时恢复骨骼显示
if (trainingStore.status === 'paused') {
  pose.value = createMockPose()
}
</script>

<template>
  <div class="training-page">

    <!-- 页面标题 -->
    <header class="training-header">
      <div>
        <h1 class="page-heading">
          实时训练
        </h1>

        <p class="page-description">
          当前动作：{{ exerciseName }}
        </p>
      </div>

      <span
        class="status-badge"
        :class="trainingStore.status"
      >
        {{ statusName }}
      </span>
    </header>

    <!-- 模拟模式说明 -->
    <div class="mock-notice">
      <Info :size="18" />
      当前为模拟训练模式，画面、次数和评分均为测试数据。
    </div>

    <div class="training-layout">

      <!-- 左侧摄像头区域 -->
      <section class="card camera-card">

        <div class="camera-header">
          <div class="camera-title">
            <Video :size="20" />
            模拟摄像头
          </div>

          <span class="mock-label">
            MOCK MODE
          </span>
        </div>

        <div class="camera-screen">

          <PoseCanvas :pose="pose" />

          <div
            v-if="!pose.detected"
            class="camera-placeholder"
          >
            <Video :size="64" />

            <h3>等待训练开始</h3>

            <p>
              点击开始按钮加载模拟骨骼数据
            </p>
          </div>

          <div
            v-if="pose.detected"
            class="detection-label"
          >
            模拟关键点已加载
          </div>

          <div
            v-if="trainingStore.status === 'paused'"
            class="pause-overlay"
          >
            <Pause :size="40" />
            <span>训练已暂停</span>
          </div>

        </div>

        <div class="camera-footer">
          <span>分辨率：640 × 480</span>
          <span>数据来源：Mock</span>
        </div>

      </section>

      <!-- 右侧实时数据 -->
      <section class="metrics-panel">

        <div class="card metric-card">
          <div class="metric-label">
            <Activity :size="20" />
            动作次数
          </div>

          <div class="metric-value">
            {{ trainingStore.count }}
            <small>次</small>
          </div>
        </div>

        <div class="card metric-card">
          <div class="metric-label">
            <Target :size="20" />
            模拟评分
          </div>

          <div class="metric-value">
            {{
              trainingStore.count
                ? trainingStore.score
                : '--'
            }}
            <small>分</small>
          </div>
        </div>

        <div class="card metric-card">
          <div class="metric-label">
            <Timer :size="20" />
            训练时长
          </div>

          <div class="metric-value time-value">
            {{ formatDuration(trainingStore.elapsedMs) }}
          </div>
        </div>

        <div class="card phase-card">
          <p>当前动作阶段</p>

          <h3>
            {{
              isActive
                ? phaseNames[trainingStore.phase]
                : '等待开始'
            }}
          </h3>
        </div>

      </section>

    </div>

    <!-- 实时反馈 -->
    <section class="card feedback-card">
      <h2>
        <Info :size="20" />
        实时反馈
      </h2>

      <p v-if="trainingStore.tips.length === 0">
        等待模拟分析数据……
      </p>

      <div
        v-for="(tip, index) in trainingStore.tips"
        :key="index"
        class="feedback-item"
      >
        <span class="feedback-dot"></span>
        {{ tip }}
      </div>
    </section>

    <!-- 训练控制按钮 -->
    <section class="card controls">

      <button
        class="control-button start-button"
        :disabled="isActive"
        @click="handleStart"
      >
        <Play :size="19" />
        开始训练
      </button>

      <button
        class="control-button pause-button"
        :disabled="trainingStore.status !== 'running'"
        @click="handlePause"
      >
        <Pause :size="19" />
        暂停
      </button>

      <button
        class="control-button resume-button"
        :disabled="trainingStore.status !== 'paused'"
        @click="handleResume"
      >
        <Play :size="19" />
        继续
      </button>

      <button
        class="control-button end-button"
        :disabled="!isActive"
        @click="handleEnd"
      >
        <Square :size="19" />
        结束训练
      </button>

      <button
        class="control-button back-button"
        :disabled="isActive"
        @click="goBack"
      >
        <ArrowLeft :size="19" />
        返回选择
      </button>

    </section>

  </div>
</template>

<style scoped>
.training-page {
  display: flex;
  flex-direction: column;
  gap: 22px;
}

.training-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.page-description {
  margin-bottom: 0;
}

.status-badge {
  background: #263449;
  color: #94a3b8;
  padding: 9px 16px;
  border-radius: 20px;
  font-size: 13px;
}

.status-badge.running {
  background: #123d36;
  color: #2dd4bf;
}

.status-badge.paused {
  background: #49381b;
  color: #fbbf24;
}

.status-badge.finished {
  background: #1e3a5f;
  color: #60a5fa;
}

.mock-notice {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 18px;
  background: rgba(45, 212, 191, 0.08);
  border: 1px solid rgba(45, 212, 191, 0.2);
  border-radius: 10px;
  color: #2dd4bf;
  font-size: 13px;
}

.training-layout {
  display: grid;
  grid-template-columns: minmax(0, 2.3fr) minmax(200px, 1fr);
  gap: 22px;
}

.camera-card {
  min-width: 0;
}

.camera-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 18px;
}

.camera-title {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #f1f5f9;
  font-weight: 600;
}

.mock-label {
  color: #64748b;
  font-size: 11px;
  letter-spacing: 1px;
}

.camera-screen {
  position: relative;
  aspect-ratio: 4 / 3;
  min-height: 260px;
  overflow: hidden;
  border: 1px solid #263449;
  border-radius: 10px;
  background-color: #080e19;

  background-image:
    linear-gradient(
      rgba(45, 212, 191, 0.04) 1px,
      transparent 1px
    ),
    linear-gradient(
      90deg,
      rgba(45, 212, 191, 0.04) 1px,
      transparent 1px
    );

  background-size: 30px 30px;
}

.camera-placeholder {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 18px;
  color: #64748b;
  text-align: center;
}

.camera-placeholder h3 {
  color: #94a3b8;
}

.camera-placeholder p {
  font-size: 13px;
}

.detection-label {
  position: absolute;
  left: 14px;
  top: 14px;
  padding: 7px 12px;
  border-radius: 6px;
  background: rgba(45, 212, 191, 0.12);
  color: #2dd4bf;
  font-size: 12px;
}

.pause-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  background: rgba(0, 0, 0, 0.55);
  color: #fbbf24;
}

.camera-footer {
  display: flex;
  justify-content: space-between;
  margin-top: 15px;
  color: #64748b;
  font-size: 12px;
}

.metrics-panel {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.metric-card {
  flex: 1;
}

.metric-label {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #94a3b8;
  font-size: 14px;
}

.metric-value {
  margin-top: 12px;
  color: #2dd4bf;
  font-size: 38px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.metric-value small {
  font-size: 14px;
  color: #94a3b8;
  font-weight: normal;
}

.time-value {
  color: #60a5fa;
}

.phase-card p {
  color: #94a3b8;
  font-size: 13px;
}

.phase-card h3 {
  color: #a78bfa;
  margin-top: 12px;
}

.feedback-card h2 {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 17px;
  margin-bottom: 18px;
}

.feedback-card p {
  color: #64748b;
}

.feedback-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 0;
  color: #cbd5e1;
  font-size: 14px;
}

.feedback-dot {
  width: 7px;
  height: 7px;
  background: #2dd4bf;
  border-radius: 50%;
}

.controls {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.control-button {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 9px;
  padding: 13px 20px;
  border: 1px solid transparent;
  border-radius: 9px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: 0.2s;
}

.control-button:hover:not(:disabled) {
  filter: brightness(1.15);
}

.control-button:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.start-button {
  background: #2dd4bf;
  color: #0b1120;
}

.pause-button {
  background: #49381b;
  color: #fbbf24;
}

.resume-button {
  background: #1e3a5f;
  color: #60a5fa;
}

.end-button {
  background: #48242d;
  color: #f87171;
}

.back-button {
  background: #263449;
  color: #cbd5e1;
}

@media (max-width: 1100px) {
  .training-layout {
    grid-template-columns: 1fr;
  }

  .metrics-panel {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
