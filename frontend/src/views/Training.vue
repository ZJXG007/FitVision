<script setup lang="ts">
import { setConnectionStatus } from '../stores/connection'
import {
  ref,
  shallowRef,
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
  ArrowLeft,
  Wifi,
  WifiOff
} from 'lucide-vue-next'

import PoseCanvas from '../components/training/PoseCanvas.vue'
import CameraView from '../components/training/CameraView.vue'
import TrainingGoal from '../components/training/TrainingGoal.vue'

import {
  IS_MOCK_MODE,
  MODE_NAME
} from '../config/runtime'

import {
  TrainingSocket,
  type SocketStatus
} from '../api/trainingSocket'

import {
  FrameSynchronizer,
  type SyncedFrame
} from '../utils/frameSync'

import {
  trainingStore,
  startTraining,
  pauseTraining,
  resumeTraining,
  finishTraining,
  finishRealTraining,
  resetTraining,
  applyTrainingAnalysis,
  collectRepScore,
  setTrainingError,
  clearTrainingError
} from '../stores/training'

import {
  exerciseNames,
  phaseNames,
  stateNames,
  formatDuration
} from '../utils/format'

import type {
  PoseData,
  Landmark,
  TrainingUpdate,
  TrainingEnded
} from '../types'

const router = useRouter()

// 基础状态
const socketStatus = ref<SocketStatus>('disconnected')

const currentFrame = shallowRef<SyncedFrame | null>(null)

const synchronizer = new FrameSynchronizer()

const pendingStart = ref(false)
const pendingEnd = ref(false)

let disposed = false
let endTimeout: ReturnType<typeof setTimeout> | null = null

const exerciseName = computed(
  () => exerciseNames[trainingStore.exercise]
)

const statusName = computed(
  () => stateNames[trainingStore.status]
)

const isActive = computed(
  () =>
    trainingStore.status === 'running' ||
    trainingStore.status === 'paused'
)

const connectionName = computed(() => {
  if (IS_MOCK_MODE) return '模拟连接'

  const names: Record<SocketStatus, string> = {
    disconnected: '未连接',
    connecting: '连接中',
    connected: '已连接',
    error: '连接异常'
  }

  return names[socketStatus.value]
})

// 模拟骨骼数据
const pose = ref<PoseData>({
  timestamp: Date.now(),
  frame_width: 640,
  frame_height: 480,
  detected: false,
  body_complete: false,
  landmarks: {}
})

let timer: ReturnType<typeof setInterval> | null = null
let lastTick = 0
let nextRepAt = 2000

function createPoint(x: number, y: number): Landmark {
  return {
    x,
    y,
    z: 0,
    visibility: 0.99,
    valid: true
  }
}

function createMockPose(): PoseData {
  const offset =
    Math.sin(trainingStore.elapsedMs / 500) * 0.035

  return {
    timestamp: Date.now(),
    frame_width: 640,
    frame_height: 480,
    detected: true,
    body_complete: true,

    landmarks: {
      nose: createPoint(0.5, 0.16 + offset),

      left_shoulder: createPoint(0.42, 0.28 + offset),
      right_shoulder: createPoint(0.58, 0.28 + offset),

      left_elbow: createPoint(0.35, 0.43 + offset),
      right_elbow: createPoint(0.65, 0.43 + offset),

      left_wrist: createPoint(0.32, 0.57 + offset),
      right_wrist: createPoint(0.68, 0.57 + offset),

      left_hip: createPoint(0.45, 0.53 + offset),
      right_hip: createPoint(0.55, 0.53 + offset),

      left_knee: createPoint(0.43, 0.72),
      right_knee: createPoint(0.57, 0.72),

      left_ankle: createPoint(0.41, 0.91),
      right_ankle: createPoint(0.59, 0.91)
    }
  }
}

// 模拟数据更新
function updateMockData() {
  pose.value = createMockPose()

  trainingStore.phase =
    Math.floor(trainingStore.elapsedMs / 1000) % 2 === 0
      ? 'up'
      : 'down'

  if (trainingStore.elapsedMs >= nextRepAt) {
    nextRepAt += 2000

    trainingStore.count++

    const score = 82 + Math.floor(Math.random() * 14)

    trainingStore.repScores.push(score)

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

// 计时器
function updateTimer() {
  if (trainingStore.status !== 'running') return

  const now = performance.now()

  trainingStore.elapsedMs += now - lastTick

  lastTick = now

  if (IS_MOCK_MODE) {
    updateMockData()
  }
}

function stopTimer() {
  if (timer !== null) {
    clearInterval(timer)
    timer = null
  }
}

function startTimer() {
  stopTimer()

  lastTick = performance.now()

  timer = setInterval(updateTimer, 100)
}

function clearEndTimeout() {
  if (endTimeout !== null) {
    clearTimeout(endTimeout)
    endTimeout = null
  }
}
// 处理真实训练数据
async function handleRealUpdate(
  update: TrainingUpdate
) {
  if (
    disposed ||
    IS_MOCK_MODE ||
    !isActive.value
  ) {
    return
  }

  try {
    collectRepScore(
      update.training_id,
      update.analysis
    )

    const frame = await synchronizer.process(update)

    if (!frame || disposed || !isActive.value) return

    const accepted = applyTrainingAnalysis(
      frame.trainingId,
      frame.frameId,
      frame.timestamp,
      frame.analysis
    )

    if (accepted) {
      currentFrame.value = frame
    }
  } catch {
    if (!disposed && isActive.value) {
      setTrainingError('视频帧解码或处理失败')
    }
  }
}

// 处理真实训练结束消息
async function handleRealEnded(
  message: TrainingEnded
) {
  if (disposed || IS_MOCK_MODE) return

  const result = finishRealTraining(message)

  if (!result) return

  pendingEnd.value = false

  clearEndTimeout()
  stopTimer()
  synchronizer.reset()

  socket.disconnect()

  await router.push({
    path: '/result',
    query: {
      session_id: String(result.id)
    }
  })
}
// 连接中断处理
function handleConnectionLost() {
  pendingStart.value = false
  pendingEnd.value = false

  clearEndTimeout()
  stopTimer()
  synchronizer.reset()

  if (isActive.value) {
    resetTraining()

    setTrainingError(
      '后端连接已中断，请先确认本次训练的存档状态'
    )
  }
}

// WebSocket 实例
const socket = new TrainingSocket({
  onStatusChange(status) {
    if (disposed) return

    socketStatus.value = status
    setConnectionStatus(status)
    if (
      status === 'connected' &&
      pendingStart.value
    ) {
      sendStartCommand()
    }

    if (
      status === 'disconnected' ||
      status === 'error'
    ) {
      handleConnectionLost()
    }
  },

  onUpdate(update) {
    void handleRealUpdate(update)
  },

  onEnded(message) {
    void handleRealEnded(message)
  },

  onError(message) {
    if (disposed) return

    setTrainingError(message)

    pendingStart.value = false
    pendingEnd.value = false

    clearEndTimeout()
  },

  onMessage(message) {
    console.log('后端状态消息：', message)
  }
})

// 发送开始训练指令
function sendStartCommand() {
  if (disposed || !pendingStart.value) return

  const sent = socket.send({
    type: 'start',
    user_id: 1,
    exercise: trainingStore.exercise
  })

  pendingStart.value = false

  if (!sent) return

  startTraining()
  startTimer()
}

// 开始训练
function handleStart() {
  if (
    isActive.value ||
    pendingStart.value ||
    pendingEnd.value
  ) {
    return
  }

  clearTrainingError()

  synchronizer.reset()
  currentFrame.value = null

  if (IS_MOCK_MODE) {
    startTraining()

    nextRepAt = 2000

    trainingStore.tips = [
      '模拟训练已开始'
    ]

    pose.value = createMockPose()

    startTimer()

    return
  }

  pendingStart.value = true

  if (socket.isConnected()) {
    sendStartCommand()
  } else {
    socket.connect()
  }
}

// 暂停训练
function handlePause() {
  if (
    trainingStore.status !== 'running' ||
    pendingEnd.value
  ) {
    return
  }

  if (!IS_MOCK_MODE) {
    if (!socket.send({ type: 'pause' })) {
      return
    }
  }

  updateTimer()
  pauseTraining()
  stopTimer()
}

// 继续训练
function handleResume() {
  if (
    trainingStore.status !== 'paused' ||
    pendingEnd.value
  ) {
    return
  }

  if (!IS_MOCK_MODE) {
    if (!socket.send({ type: 'resume' })) {
      return
    }
  }

  resumeTraining()

  if (IS_MOCK_MODE) {
    nextRepAt =
      (trainingStore.count + 1) * 2000
  }

  startTimer()
}

// 结束训练
function handleEnd() {
  if (!isActive.value || pendingEnd.value) return

  if (IS_MOCK_MODE) {
    updateTimer()
    stopTimer()

    const result = finishTraining()

    if (result) {
      router.push('/result')
    }

    return
  }

  pendingEnd.value = true

  if (!socket.send({ type: 'end' })) {
    pendingEnd.value = false
    return
  }

  updateTimer()
  stopTimer()

  // 等待后端 training_ended 消息
  clearEndTimeout()

  endTimeout = setTimeout(() => {
    setTrainingError(
      '等待训练结束消息超时，请联系后端确认存档状态'
    )
  }, 15000)
}

// 返回动作选择
function goBack() {
  if (
    isActive.value ||
    pendingStart.value ||
    pendingEnd.value
  ) {
    return
  }

  router.push('/exercise')
}

// 页面销毁时释放资源
onUnmounted(() => {
  disposed = true

  if (trainingStore.status === 'running') {
    updateTimer()
  }

  stopTimer()
  clearEndTimeout()

  synchronizer.reset()
  socket.disconnect()
  setConnectionStatus('disconnected')
  if (IS_MOCK_MODE) {
    if (trainingStore.status === 'running') {
      pauseTraining()
    }
  } else if (isActive.value) {
    resetTraining()
  }
})

if (
  IS_MOCK_MODE &&
  trainingStore.status === 'paused'
) {
  pose.value = createMockPose()
}
</script>

<template>
  <div class="training-page">
    <!-- 页面标题 -->
    <div class="training-header">
      <div>
        <h1 class="page-heading">
          实时训练
        </h1>

        <p class="page-description">
          当前项目：{{ exerciseName }}
        </p>
      </div>

      <button
        class="back-button"
        :disabled="
          isActive || pendingStart || pendingEnd
        "
        @click="goBack"
      >
        <ArrowLeft :size="18" />
        返回选择
      </button>
    </div>

    <!-- 模式与连接状态 -->
    <div class="mode-banner">
      <div class="mode-text">
        <Info :size="19" />

        <span v-if="IS_MOCK_MODE">
          当前为模拟模式，数据仅用于软件功能测试。
        </span>

        <span v-else>
          当前为真实模式，数据来自后端 WebSocket。
        </span>
      </div>

      <div class="connection-status">
        <Wifi
          v-if="
            IS_MOCK_MODE ||
            socketStatus === 'connected'
          "
          :size="17"
        />

        <WifiOff v-else :size="17" />

        {{ connectionName }}
      </div>
    </div>

    <!-- 错误提示 -->
    <div
      v-if="trainingStore.errorMessage"
      class="error-banner"
    >
      {{ trainingStore.errorMessage }}
    </div>

    <div class="training-layout">
      <!-- 左侧视频区域 -->
      <section class="card video-card">
        <div class="section-header">
          <h2>
            <Video :size="21" />
            实时画面
          </h2>

          <span
            class="status-tag"
            :class="trainingStore.status"
          >
            {{ statusName }}
          </span>
        </div>

        <!-- 模拟画面 -->
        <div
          v-if="IS_MOCK_MODE"
          class="mock-camera"
        >
          <PoseCanvas :pose="pose" />

          <div
            v-if="trainingStore.status === 'idle'"
            class="camera-placeholder"
          >
            <Video :size="52" />

            <h3>等待开始训练</h3>

            <p>点击下方按钮启动模拟数据</p>
          </div>

          <div
            v-if="trainingStore.status === 'paused'"
            class="pause-overlay"
          >
            <Pause :size="42" />
            <span>训练已暂停</span>
          </div>

          <span class="camera-label">
            MOCK
          </span>
        </div>

        <!-- 真实画面 -->
        <CameraView
          v-else
          :frame="currentFrame"
        />

        <div class="video-footer">
          <span>{{ MODE_NAME }}</span>

          <span v-if="!IS_MOCK_MODE">
            Frame ID：
            {{
              trainingStore.frameId >= 0
                ? trainingStore.frameId
                : '--'
            }}
          </span>

          <span>
            {{
              trainingStore.status === 'running'
                ? '正在接收数据'
                : statusName
            }}
          </span>
        </div>
      </section>

      <!-- 右侧数据区域 -->
      <div class="right-panel">
        <section class="card">
          <div class="section-header">
            <h2>
              <Activity :size="21" />
              实时数据
            </h2>
          </div>

          <div class="metrics-grid">
            <div class="metric-card">
              <Activity :size="22" />

              <span>完成次数</span>

              <strong>
                {{ trainingStore.count }}
              </strong>

              <small>次</small>
            </div>

            <div class="metric-card">
              <Target :size="22" />

              <span>系统评分</span>

              <strong>
                {{ trainingStore.score }}
              </strong>

              <small>分</small>
            </div>

            <div class="metric-card">
              <Timer :size="22" />

              <span>训练计时</span>

              <strong class="time-value">
                {{
                  formatDuration(
                    trainingStore.elapsedMs
                  )
                }}
              </strong>
            </div>

            <div class="metric-card">
              <Activity :size="22" />

              <span>动作阶段</span>

              <strong class="phase-value">
                {{
                  isActive
                    ? phaseNames[trainingStore.phase]
                    : '--'
                }}
              </strong>
            </div>
                    </div>
        </section>

        <!-- 训练目标进度 -->
        <TrainingGoal
          :exercise="trainingStore.exercise"
          :count="trainingStore.count"
          :score="trainingStore.score"
        />

        <!-- 实时反馈 -->
        <section class="card feedback-card">
          <div class="section-header">
            <h2>
              <Info :size="21" />
              实时反馈
            </h2>
          </div>

          <div
            v-if="
              !IS_MOCK_MODE &&
              trainingStore.reason
            "
            class="feedback-item"
          >
            {{ trainingStore.reason }}
          </div>

          <div
            v-if="trainingStore.tips.length === 0"
            class="empty-feedback"
          >
            暂无反馈信息
          </div>

          <div
            v-for="(tip, index) in trainingStore.tips"
            :key="index"
            class="feedback-item"
          >
            {{ tip }}
          </div>
        </section>
      </div>
    </div>

    <!-- 训练控制 -->
    <section class="card controls-card">
      <div class="section-header">
        <h2>训练控制</h2>
      </div>

      <div class="control-buttons">
        <button
          class="control-button start-button"
          :disabled="
            isActive || pendingStart || pendingEnd
          "
          @click="handleStart"
        >
          <Play :size="21" />

          {{
            pendingStart
              ? '正在连接'
              : '开始训练'
          }}
        </button>

        <button
          class="control-button pause-button"
          :disabled="
            trainingStore.status !== 'running' ||
            pendingEnd
          "
          @click="handlePause"
        >
          <Pause :size="21" />
          暂停训练
        </button>

        <button
          class="control-button resume-button"
          :disabled="
            trainingStore.status !== 'paused' ||
            pendingEnd
          "
          @click="handleResume"
        >
          <Play :size="21" />
          继续训练
        </button>

        <button
          class="control-button end-button"
          :disabled="
            !isActive || pendingEnd
          "
          @click="handleEnd"
        >
          <Square :size="20" />

          {{
            pendingEnd
              ? '等待结束结果'
              : '结束训练'
          }}
        </button>
      </div>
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
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.back-button {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px;
  border: 1px solid #334155;
  border-radius: 8px;
  background: #172033;
  color: #cbd5e1;
  cursor: pointer;
}

.mode-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 18px;
  border: 1px solid #164e63;
  border-radius: 10px;
  background: rgba(8, 145, 178, 0.08);
  color: #67e8f9;
  font-size: 14px;
}

.mode-text,
.connection-status {
  display: flex;
  align-items: center;
  gap: 9px;
}

.connection-status {
  white-space: nowrap;
}

.error-banner {
  padding: 14px 18px;
  border: 1px solid #7f1d1d;
  border-radius: 10px;
  background: rgba(239, 68, 68, 0.08);
  color: #fca5a5;
}

.training-layout {
  display: grid;
  grid-template-columns:
    minmax(0, 1.6fr)
    minmax(0, 1fr);
  gap: 22px;
  align-items: start;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
  gap: 12px;
}

.section-header h2 {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0;
  color: #e2e8f0;
  font-size: 18px;
}

.section-header h2 svg {
  color: #2dd4bf;
}

.status-tag {
  padding: 6px 12px;
  border-radius: 20px;
  background: #334155;
  color: #cbd5e1;
  font-size: 12px;
}

.status-tag.running {
  background: rgba(45, 212, 191, 0.15);
  color: #2dd4bf;
}

.status-tag.paused {
  background: rgba(245, 158, 11, 0.15);
  color: #fbbf24;
}

.mock-camera {
  position: relative;
  width: 100%;
  aspect-ratio: 4 / 3;
  overflow: hidden;
  border: 1px solid #263449;
  border-radius: 12px;
  background-color: #020617;
  background-image:
    linear-gradient(
      rgba(51, 65, 85, 0.22) 1px,
      transparent 1px
    ),
    linear-gradient(
      90deg,
      rgba(51, 65, 85, 0.22) 1px,
      transparent 1px
    );
  background-size: 30px 30px;
}

.camera-placeholder,
.pause-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  color: #64748b;
}

.camera-placeholder h3,
.camera-placeholder p {
  margin: 0;
}

.camera-placeholder h3 {
  color: #cbd5e1;
  font-size: 18px;
}

.camera-placeholder p {
  font-size: 14px;
}

.pause-overlay {
  background: rgba(2, 6, 23, 0.7);
  color: #fbbf24;
}

.camera-label {
  position: absolute;
  top: 12px;
  left: 12px;
  padding: 6px 10px;
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.65);
  color: #2dd4bf;
  font-size: 12px;
}

.video-footer {
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 14px;
  color: #94a3b8;
  font-size: 12px;
}

.right-panel {
  display: flex;
  flex-direction: column;
  gap: 22px;
}

.metrics-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}

.metric-card {
  display: flex;
  flex-direction: column;
  gap: 9px;
  padding: 18px;
  border: 1px solid #263449;
  border-radius: 12px;
  background: #111b2c;
}

.metric-card svg {
  color: #2dd4bf;
}

.metric-card span {
  color: #94a3b8;
  font-size: 13px;
}

.metric-card strong {
  color: #f1f5f9;
  font-size: 32px;
}

.metric-card small {
  color: #64748b;
}

.metric-card .time-value {
  font-size: 26px;
}

.metric-card .phase-value {
  font-size: 20px;
}

.feedback-card {
  min-height: 180px;
}

.feedback-item {
  padding: 12px;
  margin-bottom: 10px;
  border-left: 3px solid #2dd4bf;
  border-radius: 6px;
  background: rgba(45, 212, 191, 0.06);
  color: #cbd5e1;
  font-size: 14px;
}

.empty-feedback {
  padding: 24px 0;
  text-align: center;
  color: #64748b;
}

.control-buttons {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

.control-button {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  min-height: 48px;
  padding: 12px;
  border: none;
  border-radius: 9px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
}

.start-button {
  background: #2dd4bf;
  color: #042f2e;
}

.pause-button {
  background: #f59e0b;
  color: #451a03;
}

.resume-button {
  background: #3b82f6;
  color: white;
}

.end-button {
  background: #ef4444;
  color: white;
}

button:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

@media (max-width: 1100px) {
  .training-layout {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 700px) {
  .control-buttons {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .mode-banner {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
