<script setup lang="ts">
import { ref, computed,onMounted} from 'vue'
import { useRouter } from 'vue-router'
import { getSession }from '../api/sessions'
import {
  History,
  Activity,
  Trophy,
  Eye,
  Trash2,
  X,
  ClipboardList,
  Info
} from 'lucide-vue-next'
import type {
  ExerciseType,
  TrainingRecord
} from '../types'
import {
  historyRecords,
  deleteRecord,
  refreshRecords,
  historyLoading,
  historyError
} from '../stores/history'
import{IS_MOCK_MODE} from '../config/runtime'
import {
  exerciseNames,
  formatDateTime,
  formatDuration
} from '../utils/format'

const router = useRouter()

type HistoryFilter = 'all' | ExerciseType

const filter = ref<HistoryFilter>('all')

const selectedRecord = ref<TrainingRecord | null>(null)
const detailLoading = ref(false)
const detailError = ref('')
let detailRequestVersion = 0

const filters: {
  value: HistoryFilter
  label: string
}[] = [
  { value: 'all', label: '全部' },
  { value: 'squat', label: '深蹲' },
  { value: 'pushup', label: '俯卧撑' },
  { value: 'lunge', label: '弓步' }
]

// 历史记录筛选与排序
const filteredRecords = computed(() => {
  return historyRecords.value
    .filter(record =>
      filter.value === 'all' ||
      record.exercise === filter.value
    )
    .sort((a, b) => b.started_at - a.started_at)
})

// 训练总次数
const totalSessions = computed(() =>
  historyRecords.value.length
)

// 累计动作次数
const totalReps = computed(() =>
  historyRecords.value.reduce(
    (sum, record) => sum + record.reps,
    0
  )
)

// 平均模拟评分
const averageScore = computed(() => {
  if (totalSessions.value === 0) {
    return '0.0'
  }

  const total = historyRecords.value.reduce(
    (sum, record) => sum + record.score,
    0
  )

  return (total / totalSessions.value).toFixed(1)
})

// 查看详情
async function showDetail(record: TrainingRecord) {
  const version = ++detailRequestVersion

  selectedRecord.value = record
  detailError.value = ''
  detailLoading.value = false

  if (IS_MOCK_MODE) {
    return
  }

  detailLoading.value = true

  try {
    const detail = await getSession(record.id)

    if (version !== detailRequestVersion) {
      return
    }

    if (detail.id !== record.id) {
      throw new Error('训练记录编号不匹配')
    }

    selectedRecord.value = detail
  } catch (error) {
    if (version !== detailRequestVersion) {
      return
    }

    detailError.value =
      error instanceof Error
        ? error.message
        : '获取训练详情失败'
  } finally {
    if (version === detailRequestVersion) {
      detailLoading.value = false
    }
  }
}

// 关闭详情
function closeDetail() {
  detailRequestVersion++

  selectedRecord.value = null
  detailLoading.value = false
  detailError.value = ''
}
function goResult(record: TrainingRecord) {
  closeDetail()

  void router.push({
    path: '/result',
    query: {
      session_id: String(record.id)
    }
  })
}
// 删除记录
async function handleDelete(id: number) {
  const confirmed = window.confirm(
    '确定删除这条训练记录吗？'
  )

  if (!confirmed) return

  const success = await deleteRecord(id)

  if (!success) {
    window.alert(
      historyError.value || '删除记录失败'
    )

    return
  }

  if (selectedRecord.value?.id === id) {
    selectedRecord.value = null
  }
}
function goExercise() {
  router.push('/exercise')
}
onMounted(() => {
  void refreshRecords(1)
})
</script>

<template>
  <div class="history-page">

    <!-- 页面标题 -->
    <header class="history-header">
      <div>
        <h1 class="page-heading">训练历史</h1>

        <p class="page-description">
          查看、筛选和管理历史训练记录
        </p>
      </div>
      <button
        class="btn-primary"
        @click="goExercise"
      >
        开始新训练
      </button>
    </header>

    <!-- 运行模式提示 -->
  <div class="mock-notice">
    <Info :size="18" />

    <span v-if="IS_MOCK_MODE">
      当前为模拟模式，历史记录保存在浏览器本地。
    </span>

    <span v-else>
      当前为真实模式，历史记录来自后端数据库。
    </span>
  </div>

  <!-- 加载提示 -->
  <div v-if="historyLoading" class="card">
    正在查询训练记录……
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
    <section class="stats-grid">

      <div class="card stat-card">
        <div class="stat-label">
          <History :size="20" />
          训练总次数
        </div>

        <div class="stat-value">
          {{ totalSessions }}
          <small>次</small>
        </div>
      </div>

      <div class="card stat-card">
        <div class="stat-label">
          <Activity :size="20" />
          累计动作次数
        </div>

        <div class="stat-value blue">
          {{ totalReps }}
          <small>次</small>
        </div>
      </div>
    <div class="card stat-card">
      <div class="stat-label">
        <Trophy :size="20" />
        {{ IS_MOCK_MODE ? '平均模拟评分' : '平均系统评分' }}
      </div>

        <div class="stat-value purple">
          {{ averageScore }}
          <small>分</small>
        </div>
      </div>

    </section>

    <!-- 历史记录 -->
    <section class="card records-card">

      <div class="records-header">
        <h2>历史记录</h2>

        <span class="record-count">
          共 {{ filteredRecords.length }} 条记录
        </span>
      </div>

      <!-- 分类筛选 -->
      <div class="filter-bar">

        <button
          v-for="item in filters"
          :key="item.value"
          class="filter-button"
          :class="{ active: filter === item.value }"
          @click="filter = item.value"
        >
          {{ item.label }}
        </button>

      </div>

      <!-- 历史记录表格 -->
      <div
        v-if="filteredRecords.length > 0"
        class="table-wrapper"
      >
        <table class="history-table">

          <thead>
            <tr>
              <th>训练时间</th>
              <th>训练动作</th>
              <th>动作次数</th>
              <th>{{ IS_MOCK_MODE ? '模拟评分' : '系统评分' }}</th>
              <th>记录时长</th>
              <th>操作</th>
            </tr>
          </thead>

          <tbody>

            <tr
              v-for="record in filteredRecords"
              :key="record.id"
            >
              <td>
                {{ formatDateTime(record.started_at) }}
              </td>

              <td>
                <span
                  class="exercise-tag"
                  :class="record.exercise"
                >
                  {{ exerciseNames[record.exercise] }}
                </span>
              </td>

              <td>{{ record.reps }} 次</td>

              <td class="score-cell">
                {{ record.score }}
              </td>

              <td>
                {{
                  formatDuration(
                    Math.max(
                      0,
                      record.ended_at - record.started_at
                    )
                  )
                }}
              </td>

              <td>
                <div class="table-actions">

                  <button
                    class="detail-button"
                    @click="showDetail(record)"
                  >
                    <Eye :size="16" />
                    详情
                  </button>

                  <button
                    class="delete-button"
                    @click="handleDelete(record.id)"
                  >
                    <Trash2 :size="16" />
                    删除
                  </button>

                </div>
              </td>

            </tr>

          </tbody>
        </table>
      </div>

      <!-- 空状态 -->
      <div v-else class="empty-state">

        <ClipboardList :size="52" />

        <h3>暂无训练记录</h3>

        <p>当前分类下没有历史训练数据</p>

        <button
          v-if="filter !== 'all'"
          class="filter-button"
          @click="filter = 'all'"
        >
          查看全部记录
        </button>

        <button
          v-else
          class="btn-primary"
          @click="goExercise"
        >
          开始训练
        </button>

      </div>

    </section>

    <!-- 详情弹窗 -->
    <div
      v-if="selectedRecord"
      class="modal-overlay"
      @click.self="closeDetail"
    >
      <section
        class="detail-modal"
        role="dialog"
        aria-modal="true"
        aria-label="训练记录详情"
      >

        <div class="modal-header">
          <h2>训练记录详情</h2>

          <button
            class="close-button"
            aria-label="关闭详情"
            @click="closeDetail"
          >
            <X :size="22" />
          </button>
        </div>

                <!-- 详情加载提示 -->
        <div
          v-if="detailLoading"
          class="detail-notice"
        >
          正在获取最新训练详情……
        </div>

        <!-- 详情查询失败提示 -->
        <div
          v-if="detailError"
          class="detail-error"
        >
          {{ detailError }}

          <p>当前显示历史列表中的已有数据。</p>

          <button
            class="btn-primary"
            @click="showDetail(selectedRecord)"
          >
            重新查询
          </button>
        </div>

        <div class="detail-score">
          <strong>{{ selectedRecord.score }}</strong>

          <span>
            {{
              IS_MOCK_MODE
                ? '模拟综合评分'
                : '系统综合评分'
            }}
          </span>
        </div>

        <div class="detail-row">
          <span>记录编号</span>
          <strong>{{ selectedRecord.id }}</strong>
        </div>

        <div class="detail-row">
          <span>训练动作</span>

          <strong>
            {{ exerciseNames[selectedRecord.exercise] }}
          </strong>
        </div>

        <div class="detail-row">
          <span>开始时间</span>

          <strong>
            {{ formatDateTime(selectedRecord.started_at) }}
          </strong>
        </div>

        <div class="detail-row">
          <span>结束时间</span>

          <strong>
            {{ formatDateTime(selectedRecord.ended_at) }}
          </strong>
        </div>

        <div class="detail-row">
          <span>动作次数</span>
          <strong>{{ selectedRecord.reps }} 次</strong>
        </div>

        <div class="detail-row">
          <span>记录时长</span>

          <strong>
            {{
              formatDuration(
                Math.max(
                  0,
                  selectedRecord.ended_at -
                  selectedRecord.started_at
                )
              )
            }}
          </strong>
        </div>

        <div class="detail-feedback">
          <h3>训练反馈</h3>

          <p v-if="selectedRecord.tips.length === 0">
            暂无反馈
          </p>

          <p
            v-for="(tip, index) in selectedRecord.tips"
            :key="index"
          >
            {{ tip }}
          </p>
        </div>

                <div class="detail-actions">

          <button
            class="btn-primary"
            :disabled="detailLoading"
            @click="goResult(selectedRecord)"
          >
            查看完整训练结果
          </button>

          <button
            class="btn-primary close-modal-button"
            @click="closeDetail"
          >
            关闭
          </button>

        </div>

      </section>
    </div>

  </div>
</template>

<style scoped>
.history-page {
  display: flex;
  flex-direction: column;
  gap: 22px;
}

.history-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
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
  margin-top: 18px;
  color: #2dd4bf;
  font-size: 38px;
  font-weight: 700;
}

.stat-value small {
  color: #94a3b8;
  font-size: 14px;
  font-weight: normal;
}

.stat-value.blue {
  color: #60a5fa;
}

.stat-value.purple {
  color: #a78bfa;
}

.records-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 22px;
}

.records-header h2 {
  font-size: 19px;
}

.record-count {
  color: #94a3b8;
  font-size: 13px;
}

.filter-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 24px;
}

.filter-button {
  padding: 9px 20px;
  border: 1px solid #263449;
  border-radius: 8px;
  background: #111b2c;
  color: #94a3b8;
  cursor: pointer;
}

.filter-button:hover {
  color: #2dd4bf;
}

.filter-button.active {
  background: #123d36;
  color: #2dd4bf;
  border-color: #2dd4bf;
}

.table-wrapper {
  overflow-x: auto;
}

.history-table {
  width: 100%;
  border-collapse: collapse;
  white-space: nowrap;
  font-size: 14px;
}

.history-table th {
  padding: 16px 12px;
  text-align: left;
  color: #94a3b8;
  background: #111b2c;
  font-weight: 500;
}

.history-table td {
  padding: 18px 12px;
  border-bottom: 1px solid #263449;
  color: #cbd5e1;
}

.history-table tbody tr:hover {
  background: rgba(255, 255, 255, 0.025);
}

.exercise-tag {
  padding: 5px 12px;
  border-radius: 6px;
  font-size: 12px;
}

.exercise-tag.squat {
  color: #2dd4bf;
  background: rgba(45, 212, 191, 0.12);
}

.exercise-tag.pushup {
  color: #60a5fa;
  background: rgba(96, 165, 250, 0.12);
}

.exercise-tag.lunge {
  color: #a78bfa;
  background: rgba(167, 139, 250, 0.12);
}

.history-table .score-cell {
  color: #2dd4bf;
  font-weight: 600;
}

.table-actions {
  display: flex;
  gap: 10px;
}

.detail-button,
.delete-button {
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 7px 10px;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 12px;
}

.detail-button {
  background: rgba(96, 165, 250, 0.1);
  color: #60a5fa;
}

.delete-button {
  background: rgba(248, 113, 113, 0.1);
  color: #f87171;
}

.detail-button:hover,
.delete-button:hover {
  filter: brightness(1.3);
}

.empty-state {
  min-height: 280px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  gap: 18px;
  color: #64748b;
}

.empty-state h3 {
  color: #cbd5e1;
}

.modal-overlay {
  position: fixed;
  inset: 0;
  z-index: 1000;
  background: rgba(0, 0, 0, 0.7);
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 20px;
}

.detail-modal {
  width: 500px;
  max-width: 100%;
  max-height: 90vh;
  overflow-y: auto;
  padding: 28px;
  border-radius: 16px;
  background: #151e2d;
  border: 1px solid #263449;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.modal-header h2 {
  font-size: 20px;
}

.close-button {
  border: none;
  background: transparent;
  color: #94a3b8;
  cursor: pointer;
}

.detail-score {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 24px;
}

.detail-score strong {
  color: #2dd4bf;
  font-size: 56px;
}

.detail-score span {
  color: #94a3b8;
  font-size: 13px;
}

.detail-row {
  display: flex;
  justify-content: space-between;
  gap: 15px;
  padding: 14px 0;
  border-bottom: 1px solid #263449;
  font-size: 14px;
}

.detail-row span {
  color: #94a3b8;
}

.detail-row strong {
  color: #e2e8f0;
  font-weight: 500;
}

.detail-feedback {
  margin-top: 20px;
  padding: 15px;
  border-radius: 8px;
  background: #111b2c;
}

.detail-feedback h3 {
  font-size: 15px;
  margin-bottom: 12px;
}

.detail-feedback p {
  font-size: 13px;
  color: #94a3b8;
  line-height: 1.8;
}

.close-modal-button {
  width: 100%;
  margin-top: 24px;
}

@media (max-width: 1100px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }
}
.detail-notice {
  padding: 12px 16px;
  margin-bottom: 16px;
  background: rgba(45, 212, 191, 0.08);
  color: #67e8f9;
  border-radius: 8px;
  font-size: 14px;
}

.detail-error {
  padding: 12px 16px;
  margin-bottom: 16px;
  background: rgba(239, 68, 68, 0.1);
  color: #fca5a5;
  border-radius: 8px;
  font-size: 14px;
}
.detail-actions {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-top: 20px;
}

.detail-actions button {
  width: 100%;
  margin: 0;
}

.detail-actions button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>
