
<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'

import {
  Dumbbell,
  Activity,
  Footprints,
  CheckCircle2,
  Circle,
  ArrowRight,
  Info
} from 'lucide-vue-next'

import type { ExerciseType } from '../types'

import {
  trainingStore,
  selectExercise,
  resetTraining
} from '../stores/training'

import { exerciseNames } from '../utils/format'

const router = useRouter()

const selected = ref<ExerciseType>(
  trainingStore.exercise
)

const errorMessage = ref('')

// 动作信息
const exercises = [
  {
    id: 'squat' as ExerciseType,
    name: '深蹲',
    english: 'SQUAT',
    icon: Dumbbell,
    color: '#2dd4bf',
    description: '识别膝关节角度、躯干姿态和动作阶段。',
    features: [
      '膝关节角度',
      '动作计数',
      '姿态反馈'
    ]
  },
  {
    id: 'pushup' as ExerciseType,
    name: '俯卧撑',
    english: 'PUSH-UP',
    icon: Activity,
    color: '#60a5fa',
    description: '识别肘关节角度与身体姿态。',
    features: [
      '肘关节角度',
      '身体姿态',
      '动作计数'
    ]
  },
  {
    id: 'lunge' as ExerciseType,
    name: '弓步',
    english: 'LUNGE',
    icon: Footprints,
    color: '#a78bfa',
    description: '识别双腿关节角度及身体稳定性。',
    features: [
      '腿部角度',
      '身体稳定性',
      '动作计数'
    ]
  }
]

const selectedName = computed(() =>
  exerciseNames[selected.value]
)

// 进入训练页面
function enterTraining() {
  errorMessage.value = ''

  if (!selectExercise(selected.value)) {
    errorMessage.value = '当前还有未结束的训练，请先返回训练页面。'
    return
  }

  resetTraining()

  router.push('/training')
}
</script>

<template>
  <div class="exercise-page">

    <section>
      <h1 class="page-heading">
        选择训练动作
      </h1>

      <p class="page-description">
        选择需要进行姿态识别与评估的训练项目
      </p>
    </section>

    <!-- 模拟模式提示 -->
    <div class="notice">
      <Info :size="19" />

      <span>
        当前为模拟训练模式，无需连接摄像头。
        真实姿态识别将在后端联调阶段开放。
      </span>
    </div>

    <!-- 动作选择卡片 -->
    <section class="exercise-grid">

      <button
        v-for="item in exercises"
        :key="item.id"
        class="card exercise-card"
        :class="{ selected: selected === item.id }"
        :aria-pressed="selected === item.id"
        @click="selected = item.id"
      >
        <div class="card-top">

          <div
            class="exercise-icon"
            :style="{
              color: item.color,
              backgroundColor: item.color + '18'
            }"
          >
            <component
              :is="item.icon"
              :size="34"
            />
          </div>

          <CheckCircle2
            v-if="selected === item.id"
            :size="24"
            color="#2dd4bf"
          />

          <Circle
            v-else
            :size="24"
            color="#64748b"
          />

        </div>

        <h2>{{ item.name }}</h2>

        <div class="english">
          {{ item.english }}
        </div>

        <p class="description">
          {{ item.description }}
        </p>

        <div class="features">
          <span
            v-for="feature in item.features"
            :key="feature"
          >
            {{ feature }}
          </span>
        </div>

      </button>

    </section>

    <!-- 当前选择 -->
    <section class="card selection-panel">

      <div>
        <p class="selection-label">
          当前选择的训练动作
        </p>

        <h2 class="selected-name">
          {{ selectedName }}
        </h2>

        <p class="selection-description">
          进入训练页面后，可以进行模拟计数、
          评分及训练流程测试。
        </p>

        <p
          v-if="errorMessage"
          class="error-message"
        >
          {{ errorMessage }}
        </p>
      </div>

      <button
        class="btn-primary enter-button"
        @click="enterTraining"
      >
        进入模拟训练
        <ArrowRight :size="20" />
      </button>

    </section>

  </div>
</template>

<style scoped>
.exercise-page {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.page-description {
  margin-bottom: 0;
}

.notice {
  display: flex;
  align-items: center;
  gap: 12px;
  background: rgba(45, 212, 191, 0.08);
  border: 1px solid rgba(45, 212, 191, 0.2);
  border-radius: 10px;
  padding: 16px 20px;
  color: #2dd4bf;
  font-size: 13px;
  line-height: 1.8;
}

.notice svg {
  flex-shrink: 0;
}

.exercise-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 22px;
}

.exercise-card {
  text-align: left;
  color: #f1f5f9;
  transition: 0.2s;
  min-width: 0;
}

.exercise-card:hover {
  transform: translateY(-4px);
  border-color: #64748b;
}

.exercise-card.selected {
  border-color: #2dd4bf;
  background: #14272f;
  box-shadow: 0 0 20px rgba(45, 212, 191, 0.08);
}

.card-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 25px;
}

.exercise-icon {
  width: 72px;
  height: 72px;
  border-radius: 16px;
  display: grid;
  place-items: center;
}

.exercise-card h2 {
  font-size: 25px;
  margin-bottom: 8px;
}

.english {
  color: #64748b;
  font-size: 12px;
  letter-spacing: 2px;
}

.description {
  margin: 22px 0;
  min-height: 52px;
  color: #94a3b8;
  line-height: 1.8;
}

.features {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.features span {
  background: #253449;
  color: #cbd5e1;
  padding: 7px 10px;
  border-radius: 6px;
  font-size: 11px;
}

.selection-panel {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
}

.selection-label {
  color: #94a3b8;
  font-size: 13px;
}

.selected-name {
  color: #2dd4bf;
  font-size: 28px;
  margin: 12px 0;
}

.selection-description {
  color: #94a3b8;
  line-height: 1.8;
}

.enter-button {
  display: flex;
  align-items: center;
  gap: 12px;
  white-space: nowrap;
  padding: 15px 25px;
}

.error-message {
  color: #f87171;
  margin-top: 12px;
}

@media (max-width: 1100px) {
  .exercise-grid {
    grid-template-columns: 1fr;
  }

  .selection-panel {
    flex-wrap: wrap;
  }
}
</style>
