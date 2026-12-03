<script setup lang="ts">
import {
  ref,
  computed,
  watch
} from 'vue'

import {
  useRouter,
  useRoute
} from 'vue-router'

import {
  Trophy,
  Activity,
  Timer,
  Target,
  CheckCircle2,
  AlertCircle,
  History,
  Home,
  RotateCcw,
  Info
} from 'lucide-vue-next'

import RepScoreChart from '../components/charts/RepScoreChart.vue'
import { getRecord }from '../stores/history'
import {
  trainingStore,
  resetTraining,
  selectExercise
} from '../stores/training'

import {
  IS_MOCK_MODE,
  MODE_NAME
} from '../config/runtime'

import { getSession } from '../api/sessions'

import {
  exerciseNames,
  formatDateTime,
  formatDuration
} from '../utils/format'

import type {
  TrainingRecord
} from '../types'

const router = useRouter()
const route = useRoute()

const serverRecord = ref<TrainingRecord | null>(null)

const loading = ref(false)
const verified = ref(false)
const errorMessage = ref('')

let requestVersion = 0

// 获取 URL 中的训练记录 ID
const sessionId = computed(() => {
  const raw = route.query.session_id

  if (typeof raw !== 'string') {
    return trainingStore.sessionId
  }

  const id = Number(raw)

  return Number.isSafeInteger(id) && id > 0
    ? id
    : null
})

// 当前训练结果
const result = computed<TrainingRecord|null>(() => {
  const id=sessionId.value
  if (IS_MOCK_MODE) {
    if (id !== null && id !== undefined) {
      return getRecord(id)
        ?? (
          trainingStore.lastResult?.id === id
            ? trainingStore.lastResult
            : null
        )
    }
    return trainingStore.lastResult
  }

  if (serverRecord.value?.id === id) {
    return serverRecord.value
  }

  if (trainingStore.lastResult?.id === id) {
    return trainingStore.lastResult
  }
  return null
})

// 查询真实训练结果
async function loadResult() {
  if (IS_MOCK_MODE) return

  const version = ++requestVersion
  const id = sessionId.value

  loading.value = false
  verified.value = false
  errorMessage.value = ''
  serverRecord.value = null

  if (id === null) {
    errorMessage.value = '未找到有效的训练记录 ID'
    return
  }

  loading.value = true

  try {
    const record = await getSession(id)

    if (version !== requestVersion) return

    if (record.id !== id) {
      throw new Error('训练记录 ID 不一致')
    }

    serverRecord.value = record
    verified.value = true

    if (trainingStore.sessionId === id) {
      trainingStore.lastResult = record
      trainingStore.resultSaved = true
    }
  } catch (error) {
    if (version !== requestVersion) return

    errorMessage.value =
      error instanceof Error
        ? error.message
        : '获取训练结果失败'
  } finally {
    if (version === requestVersion) {
      loading.value = false
    }
  }
}

watch(
  sessionId,
  () => {
    void loadResult()
  },
  { immediate: true }
)

// 页面展示数据
const exerciseName = computed(() => {
  if (!result.value) return '--'

  return exerciseNames[result.value.exercise]
})

const score = computed(
  () => result.value?.score ?? 0
)

const repScores = computed(() => {
  if (!result.value) return []

  if (
    result.value.id!==trainingStore.sessionId
  ) {
    return []
  }

  return trainingStore.repScores
})

const highestScore = computed(() => {
  if (repScores.value.length === 0) {
    return '--'
  }

  return Math.max(...repScores.value)
})

const duration = computed<number>(() => {
  if (!result.value) {
    return 0
  }

  if (
    IS_MOCK_MODE &&
    result.value.id === trainingStore.sessionId
  ) {
    return Number(trainingStore.elapsedMs)
  }

  return Math.max(
    0,
    Number(result.value.ended_at) -
    Number(result.value.started_at)
  )
})
// 存档状态
const saved = computed(() => {
  return IS_MOCK_MODE
    ? trainingStore.resultSaved
    : verified.value
})

// SVG 评分圆环
const radius = 75

const circumference = 2 * Math.PI * radius

const strokeOffset = computed(() => {
  const value = Math.max(
    0,
    Math.min(100, score.value)
  )

  return circumference * (1 - value / 100)
})

// 再次训练
function trainAgain() {
  const exercise = result.value?.exercise

  if (!exercise) {
    router.push('/exercise')
    return
  }

  resetTraining()
  selectExercise(exercise)

  router.push('/training')
}

function goHistory() {
  router.push('/history')
}

function goHome() {
  router.push('/')
}

function goExercise() {
  router.push('/exercise')
}
</script>

<template>
  <div class="result-page">
    <!-- 页面标题 -->
    <div>
      <h1 class="page-heading">
        训练结果
      </h1>

      <p class="page-description">
        查看本次训练统计与系统分析结果
      </p>
    </div>

    <!-- 模式提示 -->
    <div class="mode-banner">
      <Info :size="19" />

      <span v-if="IS_MOCK_MODE">
        当前为模拟模式，结果仅用于软件功能测试。
      </span>

      <span v-else>
        当前为真实模式，训练结果由后端提供。
      </span>

      <span class="mode-label">
        {{ MODE_NAME }}
      </span>
    </div>

    <!-- 加载提示 -->
    <div
      v-if="loading"
      class="card loading-card"
    >
      正在查询后端训练记录……
    </div>

    <!-- 查询失败 -->
    <div
      v-if="errorMessage"
      class="error-banner"
    >
      <AlertCircle :size="20" />

      <span>{{ errorMessage }}</span>

      <button
        class="retry-button"
        :disabled="loading"
        @click="loadResult"
      >
        重新查询
      </button>
    </div>

    <template v-if="result">
      <!-- 完成状态 -->
      <section class="card success-card">
        <div class="success-icon">
          <Trophy :size="34" />
        </div>

        <div class="success-content">
          <h2>训练已结束</h2>

          <p>
            本次训练项目：{{ exerciseName }}
          </p>
        </div>

        <div
          class="save-status"
          :class="{ saved }"
        >
          <CheckCircle2
            v-if="saved"
            :size="18"
          />

          <AlertCircle
            v-else
            :size="18"
          />

          {{
            saved
              ? '记录已保存'
              : '存档尚未验证'
          }}
        </div>
      </section>

      <!-- 评分与训练信息 -->
      <div class="overview-grid">
        <section class="card score-card">
          <h2>系统评分</h2>

          <div class="score-ring">
            <svg viewBox="0 0 180 180">
              <circle
                cx="90"
                cy="90"
                :r="radius"
                fill="none"
                stroke="#263449"
                stroke-width="12"
              />

              <circle
                cx="90"
                cy="90"
                :r="radius"
                fill="none"
                stroke="#2dd4bf"
                stroke-width="12"
                stroke-linecap="round"
                :stroke-dasharray="circumference"
                :stroke-dashoffset="strokeOffset"
                transform="rotate(-90 90 90)"
              />
            </svg>

            <div class="score-content">
              <strong>{{ score }}</strong>
              <span>系统评分 / 100</span>
            </div>
          </div>
        </section>

        <section class="card information-card">
          <h2>训练信息</h2>

          <div class="info-row">
            <span>记录编号</span>
            <strong>#{{ result.id }}</strong>
          </div>

          <div class="info-row">
            <span>训练项目</span>
            <strong>{{ exerciseName }}</strong>
          </div>

          <div class="info-row">
            <span>开始时间</span>

            <strong>
              {{ formatDateTime(result.started_at) }}
            </strong>
          </div>

          <div class="info-row">
            <span>结束时间</span>

            <strong>
              {{ formatDateTime(result.ended_at) }}
            </strong>
          </div>

          <div class="info-row">
            <span>数据来源</span>

            <strong>
              {{
                IS_MOCK_MODE
                  ? '本地模拟数据'
                  : '后端训练记录'
              }}
            </strong>
          </div>
        </section>
      </div>

      <!-- 统计卡片 -->
      <div class="statistics-grid">
        <section class="card statistic-card">
          <Activity :size="26" />

          <span>完成次数</span>

          <strong>{{ result.reps }}</strong>

          <small>次</small>
        </section>

        <section class="card statistic-card">
          <Timer :size="26" />

          <span>
            {{
              IS_MOCK_MODE
                ? '有效计时'
                : '训练总时长'
            }}
          </span>

          <strong>
            {{ formatDuration(duration) }}
          </strong>
        </section>

        <section class="card statistic-card">
          <Target :size="26" />

          <span>最高单次评分</span>

          <strong>{{ highestScore }}</strong>

          <small>分</small>
        </section>
      </div>

      <!-- 单次评分趋势 -->
      <section class="card">
        <h2 class="section-title">
          单次评分变化
        </h2>

        <RepScoreChart
          v-if="repScores.length > 0"
          :scores="repScores"
        />

        <div v-else class="empty-content">
          暂无单次评分明细
        </div>

        <p
          v-if="!IS_MOCK_MODE"
          class="chart-note"
        >
          此图仅展示本次实时接收到的单次评分事件，
          历史记录暂不包含完整评分明细。
        </p>
      </section>

      <!-- 训练反馈 -->
      <section class="card">
        <h2 class="section-title">
          系统反馈
        </h2>

        <div
          v-if="result.tips.length === 0"
          class="empty-content"
        >
          暂无反馈信息
        </div>

        <div
          v-for="(tip, index) in result.tips"
          :key="index"
          class="feedback-item"
        >
          <Info :size="18" />

          {{ tip }}
        </div>
      </section>

      <!-- 操作按钮 -->
      <div class="action-buttons">
        <button
          class="action-button primary"
          @click="trainAgain"
        >
          <RotateCcw :size="19" />
          再次训练
        </button>

        <button
          class="action-button secondary"
          @click="goHistory"
        >
          <History :size="19" />
          查看历史
        </button>

        <button
          class="action-button secondary"
          @click="goHome"
        >
          <Home :size="19" />
          返回首页
        </button>
      </div>
    </template>

    <!-- 无训练结果 -->
    <section
      v-else-if="!loading"
      class="card empty-result"
    >
      <Trophy :size="52" />

      <h2>暂无训练结果</h2>

      <p>请先完成一次训练或查询有效记录。</p>

      <button
        class="action-button primary"
        @click="goExercise"
      >
        选择训练项目
      </button>
    </section>
  </div>
</template>

<style scoped>
.result-page {
  display: flex;
  flex-direction: column;
  gap: 22px;
}

.mode-banner {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 18px;
  border: 1px solid #164e63;
  border-radius: 10px;
  background: rgba(8, 145, 178, 0.08);
  color: #67e8f9;
  font-size: 14px;
}

.mode-label {
  margin-left: auto;
  white-space: nowrap;
}

.loading-card {
  text-align: center;
  color: #94a3b8;
}

.error-banner {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  border: 1px solid #7f1d1d;
  border-radius: 10px;
  color: #fca5a5;
  background: rgba(239, 68, 68, 0.08);
}

.retry-button {
  margin-left: auto;
  padding: 8px 12px;
  border: 1px solid #7f1d1d;
  border-radius: 7px;
  background: #451a1a;
  color: #fecaca;
  cursor: pointer;
}

.success-card {
  display: flex;
  align-items: center;
  gap: 20px;
}

.success-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 68px;
  height: 68px;
  flex-shrink: 0;
  border-radius: 16px;
  background: rgba(45, 212, 191, 0.12);
  color: #2dd4bf;
}

.success-content h2 {
  margin: 0 0 8px;
  color: #f1f5f9;
}

.success-content p {
  margin: 0;
  color: #94a3b8;
}

.save-status {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-left: auto;
  color: #fbbf24;
  font-size: 14px;
}

.save-status.saved {
  color: #2dd4bf;
}

.overview-grid {
  display: grid;
  grid-template-columns: 1fr 1.5fr;
  gap: 22px;
}

.score-card {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.score-card h2,
.information-card h2,
.section-title {
  margin: 0 0 20px;
  font-size: 18px;
  color: #e2e8f0;
}

.score-ring {
  position: relative;
  width: 200px;
  height: 200px;
}

.score-ring svg {
  width: 100%;
  height: 100%;
}

.score-content {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
}

.score-content strong {
  color: #2dd4bf;
  font-size: 48px;
}

.score-content span {
  color: #94a3b8;
  font-size: 12px;
}

.info-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 15px 0;
  border-bottom: 1px solid #263449;
  font-size: 14px;
}

.info-row:last-child {
  border-bottom: none;
}

.info-row span {
  color: #94a3b8;
}

.info-row strong {
  color: #e2e8f0;
  text-align: right;
}

.statistics-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 20px;
}

.statistic-card {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.statistic-card svg {
  color: #2dd4bf;
}

.statistic-card span {
  color: #94a3b8;
  font-size: 14px;
}

.statistic-card strong {
  color: #f1f5f9;
  font-size: 32px;
}

.statistic-card small {
  color: #64748b;
}

.feedback-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px;
  margin-bottom: 12px;
  border-left: 3px solid #2dd4bf;
  border-radius: 7px;
  background: rgba(45, 212, 191, 0.06);
  color: #cbd5e1;
}

.feedback-item svg {
  flex-shrink: 0;
  color: #2dd4bf;
}

.empty-content {
  padding: 30px 0;
  text-align: center;
  color: #64748b;
}

.chart-note {
  color: #64748b;
  font-size: 12px;
}

.action-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
}

.action-button {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  padding: 13px 22px;
  border: none;
  border-radius: 9px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
}

.primary {
  background: #2dd4bf;
  color: #042f2e;
}

.secondary {
  border: 1px solid #334155;
  background: #172033;
  color: #e2e8f0;
}

.empty-result {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  padding: 60px 20px;
  color: #64748b;
}

.empty-result h2 {
  margin: 0;
  color: #cbd5e1;
}

.empty-result p {
  margin: 0;
}

button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

@media (max-width: 1000px) {
  .overview-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 700px) {
  .statistics-grid {
    grid-template-columns: 1fr;
  }

  .success-card {
    flex-wrap: wrap;
  }

  .save-status {
    margin-left: 0;
  }

  .mode-banner {
    flex-wrap: wrap;
  }
}
</style>