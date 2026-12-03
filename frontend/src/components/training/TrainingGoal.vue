<script setup lang="ts">
import { computed, onMounted } from 'vue'

import {
  Target,
  Activity,
  ClipboardList
} from 'lucide-vue-next'

import type { ExerciseType } from '../../types'

import {
  trainingPlans,
  plansLoading,
  plansError,
  refreshPlans
} from '../../stores/plans'

const props = defineProps<{
  exercise: ExerciseType
  count: number
  score: number
}>()

// 获取当前动作对应的计划
const currentPlan = computed(() => {
  return trainingPlans.value.find(
    plan => plan.exercise === props.exercise
  )
})

// 计算次数进度
const progress = computed(() => {
  const target = currentPlan.value?.target_reps

  if (!target || target <= 0) return 0

  return Math.min(
    100,
    Math.max(
      0,
      Math.round(props.count / target * 100)
    )
  )
})

// 判断次数目标状态
const repsCompleted = computed(() => {
  if (!currentPlan.value) return false

  return props.count >= currentPlan.value.target_reps
})

// 判断系统评分目标状态
const scoreCompleted = computed(() => {
  if (!currentPlan.value || props.count === 0) {
    return false
  }

  return props.score >= currentPlan.value.target_score
})

onMounted(() => {
  void refreshPlans(1)
})
</script>

<template>
  <section class="card goal-card">

    <div class="goal-header">
      <Target :size="22" />
      <h2>训练目标</h2>
    </div>

    <div v-if="plansLoading" class="empty-message">
      正在加载训练计划……
    </div>

    <div v-else-if="plansError" class="empty-message">
      {{ plansError }}

      <button
        class="retry-button"
        @click="refreshPlans(1)"
      >
        重新加载
      </button>
    </div>

    <template v-else-if="currentPlan">

      <!-- 次数进度 -->
      <div class="goal-section">

        <div class="goal-label">

          <span>
            <Activity :size="17" />
            次数进度
          </span>

          <strong>
            {{ count }} / {{ currentPlan.target_reps }}
          </strong>

        </div>

        <div
          class="progress-track"
          role="progressbar"
          :aria-valuenow="progress"
          :aria-valuemin="0"
          :aria-valuemax="100"
          aria-label="次数目标进度"
        >
          <div
            class="progress-fill"
            :style="{ width: progress + '%' }"
          ></div>
        </div>

        <div class="progress-footer">

          <span>{{ progress }}%</span>

          <span
            :class="{ completed: repsCompleted }"
          >
            {{
              repsCompleted
                ? '已达到设定次数'
                : '尚未达到设定次数'
            }}
          </span>

        </div>

      </div>

      <!-- 系统评分 -->
      <div class="score-grid">

        <div class="score-item">

          <span>目标系统评分</span>

          <strong>
            {{ currentPlan.target_score }}
            <small>分</small>
          </strong>

        </div>

        <div class="score-item">

          <span>当前系统评分</span>

          <strong>
            {{ count > 0 ? score.toFixed(1) : '--' }}
            <small>分</small>
          </strong>

        </div>

      </div>

      <div class="score-status">

        <span
          v-if="count === 0"
        >
          暂无有效计数结果
        </span>

        <span
          v-else
          :class="{ completed: scoreCompleted }"
        >
          {{
            scoreCompleted
              ? '已达到设定评分'
              : '尚未达到设定评分'
          }}
        </span>

      </div>

      <p class="goal-note">
        目标仅用于记录与软件评估展示，
        不代表健康标准，也不要求继续训练直至达标。
      </p>

    </template>

    <!-- 没有对应计划 -->
    <div v-else class="empty-state">

      <ClipboardList :size="36" />

      <p>当前动作暂无训练计划</p>

      <RouterLink
        to="/plans"
        class="plan-link"
      >
        前往训练计划
      </RouterLink>

    </div>

  </section>
</template>

<style scoped>
.goal-card {
  display: flex;
  flex-direction: column;
  gap: 22px;
}

.goal-header {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #2dd4bf;
}

.goal-header h2 {
  margin: 0;
  font-size: 18px;
  color: #f1f5f9;
}

.goal-section {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.goal-label {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.goal-label span {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #94a3b8;
  font-size: 14px;
}

.goal-label strong {
  color: #f1f5f9;
  font-size: 18px;
}

.progress-track {
  height: 12px;
  background: #0b1120;
  border-radius: 20px;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(
    90deg,
    #0d9488,
    #2dd4bf
  );
  border-radius: 20px;
  transition: width 0.3s ease;
}

.progress-footer {
  display: flex;
  justify-content: space-between;
  color: #94a3b8;
  font-size: 13px;
}

.completed {
  color: #2dd4bf;
}

.score-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.score-item {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 16px;
  background: #0b1120;
  border: 1px solid #263449;
  border-radius: 10px;
}

.score-item span {
  color: #94a3b8;
  font-size: 13px;
}

.score-item strong {
  font-size: 28px;
  color: #f1f5f9;
}

.score-item small {
  font-size: 13px;
  color: #94a3b8;
}

.score-status {
  font-size: 14px;
  color: #94a3b8;
}

.goal-note {
  margin: 0;
  font-size: 12px;
  line-height: 1.6;
  color: #94a3b8;
}

.empty-message {
  color: #94a3b8;
  padding: 16px 0;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  padding: 20px;
  color: #94a3b8;
}

.plan-link,
.retry-button {
  color: #2dd4bf;
  text-decoration: none;
  background: transparent;
  border: none;
  cursor: pointer;
}

.plan-link:hover {
  text-decoration: underline;
}
</style>