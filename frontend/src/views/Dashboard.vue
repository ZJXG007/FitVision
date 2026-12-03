<script setup lang="ts">
import { computed,onMounted } from 'vue'
import { useRouter } from 'vue-router'
import {
  Activity,
  Dumbbell,
  TrendingUp,
  Trophy,
  ArrowRight,
  History
} from 'lucide-vue-next'

import ScoreTrend from '../components/charts/ScoreTrend.vue'
import ExercisePie from '../components/charts/ExercisePie.vue'

import { 
  historyRecords,
  refreshRecords, 
  historyLoading,
  historyError
} from '../stores/history'
import { IS_MOCK_MODE } from '../config/runtime'

import {
  exerciseNames,
  formatDateTime,
  formatDuration
} from '../utils/format'

const router = useRouter()

// 当前使用模拟训练记录
const records = historyRecords

// 统计数据

const totalSessions = computed(() =>
  records.value.length
)

const totalReps = computed(() =>
  records.value.reduce(
    (sum, record) => sum + record.reps,
    0
  )
)

const averageScore = computed(() => {
  if (records.value.length === 0) {
    return '0.0'
  }

  const total = records.value.reduce(
    (sum, record) => sum + record.score,
    0
  )

  return (total / records.value.length).toFixed(1)
})

const highestScore = computed(() =>
  records.value.length > 0
    ? Math.max(
        ...records.value.map(record => record.score)
      )
    : 0
)

const recentRecords = computed(() =>
  [...records.value]
    .sort((a, b) => b.started_at - a.started_at)
    .slice(0, 5)
)

// 统计卡片
const statistics = computed(() => [
  {
    title: '训练次数',
    value: totalSessions.value,
    unit: '次',
    icon: Activity,
    color: '#2dd4bf'
  },
  {
    title: '累计动作',
    value: totalReps.value,
    unit: '次',
    icon: Dumbbell,
    color: '#60a5fa'
  },
  {
    title: '平均评分',
    value: averageScore.value,
    unit: '分',
    icon: TrendingUp,
    color: '#a78bfa'
  },
  {
    title: '最高评分',
    value: highestScore.value,
    unit: '分',
    icon: Trophy,
    color: '#fbbf24'
  }
])
onMounted(() => {
  void refreshRecords(1)
})
</script>

<template>
  <div class="dashboard">

    <!-- 欢迎区域 -->
    <section class="welcome">
      <div>
        <h1 class="page-heading">
          欢迎使用 FitVision
        </h1>

        <p class="page-description">
          AI 智能健身与姿态评估系统 · 数据概览
        </p>
      </div>

      <button
        class="btn-primary start-button"
        @click="router.push('/exercise')"
      >
        开始训练
        <ArrowRight :size="18" />
      </button>
    </section>

    <!-- 数据来源 -->
<div class="data-notice">
  <span v-if="IS_MOCK_MODE">
    当前展示本地模拟训练数据。
  </span>

  <span v-else>
    当前展示后端数据库中的训练记录。
  </span>
</div>

<!-- 加载提示 -->
<div v-if="historyLoading" class="card">
  正在加载训练统计数据……
</div>

<!-- 错误提示 -->
<div
  v-if="historyError"
  class="card"
  style="color: #fca5a5"
>
  {{ historyError }}

  <button
    class="btn-primary"
    @click="refreshRecords(1)"
  >
    重新查询
  </button>
</div>

    <!-- 统计卡片 -->
    <section class="statistics-grid">
      <div
        v-for="item in statistics"
        :key="item.title"
        class="card statistic-card"
      >
        <div class="statistic-top">
          <span>{{ item.title }}</span>

          <div
            class="statistic-icon"
            :style="{
              color: item.color,
              backgroundColor: item.color + '18'
            }"
          >
            <component
              :is="item.icon"
              :size="23"
            />
          </div>
        </div>

        <div class="statistic-value">
          <strong :style="{ color: item.color }">
            {{ item.value }}
          </strong>

          <span>{{ item.unit }}</span>
        </div>
      </div>
    </section>

    <!-- 图表区域 -->
    <section class="charts-grid">

      <div class="card">
        <h2 class="section-title">
          训练评分趋势
        </h2>

        <p class="section-description">
          历史训练评分变化情况
        </p>

        <ScoreTrend :records="records" />
      </div>

      <div class="card">
        <h2 class="section-title">
          训练动作分布
        </h2>

        <p class="section-description">
          不同训练动作的场次占比
        </p>

        <ExercisePie :records="records" />
      </div>

    </section>

    <!-- 最近训练记录 -->
    <section class="card">

      <div class="table-heading">
        <h2 class="section-title">
          <History :size="20" />
          最近训练记录
        </h2>

        <button
          class="text-button"
          @click="router.push('/history')"
        >
          查看全部
          <ArrowRight :size="16" />
        </button>
      </div>

      <div class="table-wrapper">
        <table>
          <thead>
            <tr>
              <th>训练动作</th>
              <th>训练时间</th>
              <th>动作次数</th>
              <th>训练时长</th>
              <th>综合评分</th>
            </tr>
          </thead>

          <tbody>
            <tr
              v-for="record in recentRecords"
              :key="record.id"
            >
              <td>
                {{ exerciseNames[record.exercise] }}
              </td>

              <td>
                {{ formatDateTime(record.started_at) }}
              </td>

              <td>{{ record.reps }} 次</td>

              <td>
                {{
                  formatDuration(
                    record.ended_at - record.started_at
                  )
                }}
              </td>

              <td>
                <span class="score-tag">
                  {{ record.score }} 分
                </span>
              </td>
            </tr>

            <tr v-if="recentRecords.length === 0">
              <td colspan="5" class="empty">
                暂无训练记录
              </td>
            </tr>
          </tbody>
        </table>
      </div>

    </section>
  </div>
</template>

<style scoped>
.dashboard {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.welcome {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
}

.welcome .page-description {
  margin-bottom: 0;
}

.start-button {
  display: flex;
  align-items: center;
  gap: 10px;
  white-space: nowrap;
}

.data-notice {
  color: #94a3b8;
  font-size: 12px;
}

.statistics-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 20px;
}

.statistic-card {
  transition: 0.2s;
}

.statistic-card:hover {
  transform: translateY(-3px);
  border-color: #475569;
}

.statistic-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  color: #94a3b8;
  gap: 10px;
}

.statistic-icon {
  width: 45px;
  height: 45px;
  border-radius: 12px;
  display: grid;
  place-items: center;
  flex-shrink: 0;
}

.statistic-value {
  display: flex;
  align-items: baseline;
  gap: 8px;
  margin-top: 20px;
}

.statistic-value strong {
  font-size: 34px;
  font-weight: 600;
}

.statistic-value span {
  color: #94a3b8;
  font-size: 13px;
}

.charts-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr);
  gap: 20px;
}

.charts-grid .card {
  min-width: 0;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 17px;
  font-weight: 600;
  color: #f1f5f9;
}

.section-description {
  color: #64748b;
  font-size: 12px;
  margin-top: 8px;
}

.table-heading {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.text-button {
  background: transparent;
  border: none;
  color: #2dd4bf;
  display: flex;
  align-items: center;
  gap: 6px;
}

.table-wrapper {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  white-space: nowrap;
}

th,
td {
  text-align: left;
  padding: 16px 12px;
  border-bottom: 1px solid #263449;
}

th {
  color: #94a3b8;
  font-size: 13px;
  font-weight: 500;
  background: #111b2c;
}

td {
  color: #e2e8f0;
  font-size: 14px;
}

tbody tr:hover {
  background: #1e293b;
}

.score-tag {
  color: #2dd4bf;
  background: rgba(45, 212, 191, 0.1);
  padding: 6px 12px;
  border-radius: 6px;
  font-weight: 600;
}

.empty {
  text-align: center;
  color: #64748b;
}

@media (max-width: 1250px) {
  .statistics-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 1000px) {
  .charts-grid {
    grid-template-columns: 1fr;
  }

  .welcome {
    flex-wrap: wrap;
  }
}
</style>
