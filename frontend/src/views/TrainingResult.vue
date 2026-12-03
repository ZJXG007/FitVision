
<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import {
  CheckCircle2,
  Activity,
  Timer,
  Trophy,
  RotateCcw,
  History,
  House,
  Info,
  ClipboardList
} from 'lucide-vue-next'

import RepScoreChart from '../components/charts/RepScoreChart.vue'

import {
  trainingStore,
  resetTraining
} from '../stores/training'

import {
  exerciseNames,
  formatDuration,
  formatDateTime
} from '../utils/format'

const router = useRouter()

const result = computed(() =>
  trainingStore.lastResult
)

const score = computed(() =>
  result.value?.score ?? 0
)

const exerciseName = computed(() =>
  result.value
    ? exerciseNames[result.value.exercise]
    : ''
)

const repScores = computed(() =>
  trainingStore.repScores
)

const highestScore = computed(() =>
  repScores.value.length > 0
    ? Math.max(...repScores.value)
    : 0
)

const duration = computed(() =>
  formatDuration(trainingStore.elapsedMs)
)

const circumference = 2 * Math.PI * 75

const scoreOffset = computed(() =>
  circumference * (
    1 - Math.min(100, Math.max(0, score.value)) / 100
  )
)

// 再次训练相同动作
function trainAgain() {
  resetTraining()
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

    <!-- 没有训练结果时 -->
    <section
      v-if="!result"
      class="card empty-result"
    >
      <ClipboardList :size="64" />

      <h2>暂无训练结果</h2>

      <p>
        请先完成一次模拟训练，
        系统将自动生成训练报告。
      </p>

      <button
        class="btn-primary"
        @click="goExercise"
      >
        前往动作选择
      </button>
    </section>

    <!-- 训练报告 -->
    <template v-else>

      <header class="result-header">
        <div class="header-left">

          <div class="success-icon">
            <CheckCircle2 :size="32" />
          </div>

          <div>
            <h1 class="page-heading">
              训练完成
            </h1>

            <p class="page-description">
              {{ exerciseName }} · 模拟训练报告
            </p>
          </div>

        </div>

        <span
          class="saved-label"
          :class="{ failed: !trainingStore.resultSaved }"
        >
          {{
            trainingStore.resultSaved
              ? '记录已保存'
              : '本地保存失败'
          }}
        </span>
      </header>

      <!-- 模拟模式提示 -->
      <div class="mock-notice">
        <Info :size="18" />

        本报告由模拟数据生成，仅用于软件功能测试。
      </div>

      <!-- 综合评分 -->
      <section class="card overview-card">

        <div class="score-ring">
          <svg viewBox="0 0 180 180">

            <circle
              cx="90"
              cy="90"
              r="75"
              fill="none"
              stroke="#263449"
              stroke-width="11"
            />

            <circle
              cx="90"
              cy="90"
              r="75"
              fill="none"
              stroke="#2dd4bf"
              stroke-width="11"
              stroke-linecap="round"
              :stroke-dasharray="circumference"
              :stroke-dashoffset="scoreOffset"
              transform="rotate(-90 90 90)"
            />

          </svg>

          <div class="score-content">
            <strong>{{ score }}</strong>
            <span>模拟综合评分</span>
          </div>
        </div>

        <div class="overview-info">
          <h2>{{ exerciseName }}训练报告</h2>

          <p>
            开始时间：
            {{ formatDateTime(result.started_at) }}
          </p>

          <p>
            结束时间：
            {{ formatDateTime(result.ended_at) }}
          </p>

          <p>
            训练记录编号：{{ result.id }}
          </p>

          <div class="complete-label">
            <CheckCircle2 :size="17" />
            模拟训练流程已完成
          </div>
        </div>

      </section>

      <!-- 统计卡片 -->
      <section class="stats-grid">

        <div class="card stat-card">
          <div class="stat-label">
            <Activity :size="20" />
            动作总次数
          </div>

          <div class="stat-value">
            {{ result.reps }}
            <small>次</small>
          </div>
        </div>

        <div class="card stat-card">
          <div class="stat-label">
            <Timer :size="20" />
            有效训练时长
          </div>

          <div class="stat-value blue">
            {{ duration }}
          </div>
        </div>

        <div class="card stat-card">
          <div class="stat-label">
            <Trophy :size="20" />
            最高单次模拟评分
          </div>

          <div class="stat-value purple">
            {{ highestScore }}
            <small>分</small>
          </div>
        </div>

      </section>

      <!-- 单次动作评分趋势 -->
      <section class="card chart-card">

        <h2>单次动作评分趋势</h2>

        <p class="section-description">
          展示本次模拟训练中的每次动作评分
        </p>

        <RepScoreChart :scores="repScores" />

      </section>

      <!-- 训练反馈 -->
      <section class="card feedback-card">

        <h2>训练反馈</h2>

        <p
          v-if="result.tips.length === 0"
          class="section-description"
        >
          暂无反馈数据
        </p>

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
      <section class="card action-panel">

        <button
          class="result-button primary"
          @click="trainAgain"
        >
          <RotateCcw :size="19" />
          再次训练
        </button>

        <button
          class="result-button"
          @click="goHistory"
        >
          <History :size="19" />
          查看历史
        </button>

        <button
          class="result-button"
          @click="goHome"
        >
          <House :size="19" />
          返回首页
        </button>

      </section>

    </template>

  </div>
</template>

<style scoped>
.result-page {
  display: flex;
  flex-direction: column;
  gap: 22px;
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.success-icon {
  width: 64px;
  height: 64px;
  display: grid;
  place-items: center;
  border-radius: 16px;
  background: #123d36;
  color: #2dd4bf;
}

.page-description {
  margin-bottom: 0;
}

.saved-label {
  background: #123d36;
  color: #2dd4bf;
  border-radius: 20px;
  padding: 9px 16px;
  font-size: 13px;
}

.saved-label.failed {
  background: #48242d;
  color: #f87171;
}

.mock-notice {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 18px;
  border-radius: 10px;
  background: rgba(45, 212, 191, 0.08);
  border: 1px solid rgba(45, 212, 191, 0.2);
  color: #2dd4bf;
  font-size: 13px;
}

.overview-card {
  display: flex;
  align-items: center;
  gap: 50px;
  padding: 35px;
}

.score-ring {
  position: relative;
  width: 210px;
  height: 210px;
  flex-shrink: 0;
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
}

.score-content strong {
  font-size: 58px;
  color: #2dd4bf;
}

.score-content span {
  font-size: 13px;
  color: #94a3b8;
}

.overview-info h2 {
  margin-bottom: 22px;
  font-size: 25px;
}

.overview-info p {
  color: #94a3b8;
  margin-bottom: 12px;
  font-size: 14px;
}

.complete-label {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #2dd4bf;
  margin-top: 22px;
  font-size: 14px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 22px;
}

.stat-label {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #94a3b8;
  font-size: 14px;
}

.stat-value {
  color: #2dd4bf;
  font-size: 38px;
  font-weight: 700;
  margin-top: 18px;
}

.stat-value small {
  font-size: 14px;
  font-weight: normal;
  color: #94a3b8;
}

.stat-value.blue {
  color: #60a5fa;
}

.stat-value.purple {
  color: #a78bfa;
}

.chart-card h2,
.feedback-card h2 {
  font-size: 18px;
  margin-bottom: 12px;
}

.section-description {
  color: #64748b;
  font-size: 13px;
  margin-bottom: 15px;
}

.feedback-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 0;
  color: #cbd5e1;
  font-size: 14px;
}

.feedback-item svg {
  color: #2dd4bf;
}

.action-panel {
  display: flex;
  flex-wrap: wrap;
  gap: 15px;
}

.result-button {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  padding: 14px 24px;
  background: #263449;
  color: #cbd5e1;
  border: none;
  border-radius: 9px;
  cursor: pointer;
  font-size: 14px;
  font-weight: 600;
  transition: 0.2s;
}

.result-button:hover {
  filter: brightness(1.15);
}

.result-button.primary {
  background: #2dd4bf;
  color: #0b1120;
}

.empty-result {
  min-height: 450px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 22px;
  text-align: center;
}

.empty-result svg {
  color: #64748b;
}

.empty-result p {
  color: #94a3b8;
}

@media (max-width: 1100px) {
  .overview-card {
    flex-direction: column;
    text-align: center;
    gap: 20px;
  }

  .complete-label {
    justify-content: center;
  }

  .stats-grid {
    grid-template-columns: 1fr;
  }
}
</style>
