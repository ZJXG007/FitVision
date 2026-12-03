<script setup lang="ts">
import {
  ref,
  reactive,
  computed,
  onMounted
} from 'vue'

import {
  ClipboardList,
  Plus,
  Pencil,
  Trash2,
  Target,
  Activity,
  X,
  Info,
  Save
} from 'lucide-vue-next'

import type {
  ExerciseType,
  TrainingPlan
} from '../types'

import { exerciseNames } from '../utils/format'

import { IS_MOCK_MODE } from '../config/runtime'

import {
  trainingPlans,
  plansLoading,
  plansSaving,
  plansError,
  refreshPlans,
  addTrainingPlan,
  editTrainingPlan,
  removeTrainingPlan
} from '../stores/plans'

const showForm = ref(false)

const editingId = ref<number | null>(null)

const formError = ref('')

const successMessage = ref('')

const form = reactive({
  exercise: 'squat' as ExerciseType,
  target_reps: 10,
  target_score: 85
})

const exercises: ExerciseType[] = [
  'squat',
  'pushup',
  'lunge'
]

const totalPlans = computed(
  () => trainingPlans.value.length
)

const exerciseCount = computed(
  () => new Set(
    trainingPlans.value.map(
      plan => plan.exercise
    )
  ).size
)

function openCreateForm() {
  editingId.value = null

  form.exercise = 'squat'
  form.target_reps = 10
  form.target_score = 85

  formError.value = ''
  plansError.value = ''
  successMessage.value = ''

  showForm.value = true
}

function openEditForm(plan: TrainingPlan) {
  editingId.value = plan.id

  form.exercise = plan.exercise
  form.target_reps = plan.target_reps
  form.target_score = plan.target_score

  formError.value = ''
  plansError.value = ''
  successMessage.value = ''

  showForm.value = true
}

function closeForm() {
  if (plansSaving.value) return

  showForm.value = false
  editingId.value = null
  formError.value = ''
}

function validateForm(): boolean {
  formError.value = ''

  if (!exercises.includes(form.exercise)) {
    formError.value = '请选择有效训练动作'
    return false
  }

  if (
    !Number.isInteger(form.target_reps) ||
    form.target_reps <= 0
  ) {
    formError.value = '目标次数必须为正整数'
    return false
  }

  if (
    !Number.isFinite(form.target_score) ||
    form.target_score < 0 ||
    form.target_score > 100
  ) {
    formError.value = '目标评分必须在0至100之间'
    return false
  }

  return true
}

async function submitForm() {
  if (plansSaving.value) return

  if (!validateForm()) return

  const data = {
    exercise: form.exercise,
    target_reps: form.target_reps,
    target_score: form.target_score
  }

  const isEditing = editingId.value !== null

  let success: boolean

  if (editingId.value !== null) {
    success = await editTrainingPlan(
      editingId.value,
      data
    )
  } else {
    success = await addTrainingPlan(data)
  }

  if (success) {
    successMessage.value = isEditing
      ? '训练计划修改成功'
      : '训练计划新增成功'

    closeForm()
  } else {
    formError.value =
      plansError.value || '保存训练计划失败'
  }
}

async function handleDelete(id: number) {
  if (plansSaving.value) return

  const confirmed = window.confirm(
    '确定删除该训练计划吗？'
  )

  if (!confirmed) return

  successMessage.value = ''

  const success = await removeTrainingPlan(id)

  if (success) {
    successMessage.value = '训练计划删除成功'
  }
}

onMounted(() => {
  void refreshPlans(1)
})
</script>

<template>
  <div class="plans-page">

    <!-- 页面标题 -->
    <header class="plans-header">

      <div>
        <h1 class="page-heading">
          训练计划
        </h1>

        <p class="page-description">
          管理训练项目与系统评估目标
        </p>
      </div>

      <button
        class="btn-primary"
        :disabled="plansLoading || plansSaving"
        @click="openCreateForm"
      >
        <Plus :size="18" />
        新建计划
      </button>

    </header>

    <!-- 模式提示 -->
    <div class="mode-notice">

      <Info :size="18" />

      <span v-if="IS_MOCK_MODE">
        当前为模拟模式，计划保存在浏览器本地。
        请使用虚构测试数据。
      </span>

      <span v-else>
        当前为后端接口模式，计划由服务器管理。
      </span>

    </div>

    <!-- 加载提示 -->
    <div v-if="plansLoading" class="card">
      正在加载训练计划……
    </div>

    <!-- 错误提示 -->
    <div v-if="plansError" class="error-message">

      {{ plansError }}

      <button
        class="secondary-button"
        :disabled="plansLoading || plansSaving"
        @click="refreshPlans(1)"
      >
        重新查询
      </button>

    </div>

    <!-- 成功提示 -->
    <div
      v-if="successMessage"
      class="success-message"
    >
      {{ successMessage }}
    </div>

    <!-- 统计卡片 -->
    <section class="summary-grid">

      <div class="card summary-card">

        <ClipboardList :size="26" />

        <div>
          <p>训练计划总数</p>
          <strong>{{ totalPlans }}</strong>
        </div>

      </div>

      <div class="card summary-card">

        <Activity :size="26" />

        <div>
          <p>覆盖动作种类</p>
          <strong>{{ exerciseCount }}</strong>
        </div>

      </div>

    </section>

    <!-- 训练计划列表 -->
    <section
      v-if="trainingPlans.length > 0"
      class="plan-grid"
    >

      <article
        v-for="plan in trainingPlans"
        :key="plan.id"
        class="card plan-card"
      >

        <div class="plan-header">

          <div class="plan-icon">
            <ClipboardList :size="26" />
          </div>

          <div class="plan-title">
            <h2>
              {{ exerciseNames[plan.exercise] }}
            </h2>

            <span>训练计划</span>
          </div>

        </div>

        <div class="target-grid">

          <div class="target-item">

            <span>
              <Activity :size="16" />
              目标次数
            </span>

            <strong>
              {{ plan.target_reps }}
              <small>次</small>
            </strong>

          </div>

          <div class="target-item">

            <span>
              <Target :size="16" />
              目标评分
            </span>

            <strong>
              {{ plan.target_score }}
              <small>分</small>
            </strong>

          </div>

        </div>

        <div class="plan-actions">

          <button
            class="secondary-button"
            :disabled="plansSaving"
            @click="openEditForm(plan)"
          >
            <Pencil :size="16" />
            编辑
          </button>

          <button
            class="delete-button"
            :disabled="plansSaving"
            @click="handleDelete(plan.id)"
          >
            <Trash2 :size="16" />
            删除
          </button>

        </div>

      </article>

    </section>

    <!-- 空状态 -->
    <section
      v-else-if="!plansLoading && !plansError"
      class="card empty-state"
    >

      <ClipboardList :size="54" />

      <h2>暂无训练计划</h2>

      <p>可以新建计划，体验训练目标管理功能。</p>

      <button
        class="btn-primary"
        @click="openCreateForm"
      >
        <Plus :size="18" />
        新建计划
      </button>

    </section>

    <!-- 新增及编辑弹窗 -->
    <div
      v-if="showForm"
      class="modal-overlay"
      @click.self="closeForm"
    >

      <div
        class="modal-card"
        role="dialog"
        aria-modal="true"
        aria-label="训练计划编辑"
      >

        <div class="modal-header">

          <h2>
            {{
              editingId === null
                ? '新建训练计划'
                : '编辑训练计划'
            }}
          </h2>

          <button
            class="close-button"
            :disabled="plansSaving"
            aria-label="关闭"
            @click="closeForm"
          >
            <X :size="22" />
          </button>

        </div>

        <form @submit.prevent="submitForm">

          <label class="form-item">

            <span>训练动作</span>

            <select v-model="form.exercise">

              <option
                v-for="exercise in exercises"
                :key="exercise"
                :value="exercise"
              >
                {{ exerciseNames[exercise] }}
              </option>

            </select>

          </label>

          <label class="form-item">

            <span>目标次数</span>

            <input
              v-model.number="form.target_reps"
              type="number"
              min="1"
              step="1"
              required
            />

          </label>

          <label class="form-item">

            <span>目标系统评分</span>

            <input
              v-model.number="form.target_score"
              type="number"
              min="0"
              max="100"
              step="1"
              required
            />

          </label>

          <p class="form-note">
            目标评分用于软件功能演示，
            不代表身体健康评价。
          </p>

          <div
            v-if="formError"
            class="error-message"
          >
            {{ formError }}
          </div>

          <div class="modal-actions">

            <button
              type="button"
              class="secondary-button"
              :disabled="plansSaving"
              @click="closeForm"
            >
              取消
            </button>

            <button
              type="submit"
              class="btn-primary"
              :disabled="plansSaving"
            >
              <Save :size="18" />

              {{
                plansSaving
                  ? '正在保存…'
                  : '保存计划'
              }}
            </button>

          </div>

        </form>

      </div>

    </div>

  </div>
</template>

<style scoped>
.plans-page {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.plans-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.mode-notice {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 18px;
  background: rgba(45, 212, 191, 0.08);
  color: #67e8f9;
  border: 1px solid rgba(45, 212, 191, 0.2);
  border-radius: 10px;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 20px;
}

.summary-card {
  display: flex;
  align-items: center;
  gap: 20px;
  color: #2dd4bf;
}

.summary-card p {
  color: #94a3b8;
  margin: 0 0 8px;
}

.summary-card strong {
  font-size: 30px;
  color: #f1f5f9;
}

.plan-grid {
  display: grid;
  grid-template-columns: repeat(
    auto-fit,
    minmax(260px, 1fr)
  );
  gap: 24px;
}

.plan-card {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.plan-header {
  display: flex;
  align-items: center;
  gap: 14px;
}

.plan-icon {
  width: 54px;
  height: 54px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(45, 212, 191, 0.12);
  color: #2dd4bf;
  border-radius: 12px;
}

.plan-title h2 {
  margin: 0 0 6px;
  color: #f1f5f9;
}

.plan-title span {
  font-size: 13px;
  color: #94a3b8;
}

.target-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.target-item {
  background: #0b1120;
  border: 1px solid #263449;
  border-radius: 10px;
  padding: 16px;
}

.target-item > span {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #94a3b8;
  font-size: 13px;
}

.target-item strong {
  display: block;
  margin-top: 12px;
  color: #2dd4bf;
  font-size: 28px;
}

.target-item small {
  color: #94a3b8;
  font-size: 13px;
}

.plan-actions {
  display: flex;
  gap: 12px;
}

.secondary-button,
.delete-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 10px 16px;
  border-radius: 8px;
  cursor: pointer;
}

.secondary-button {
  background: #1e293b;
  color: #e2e8f0;
  border: 1px solid #334155;
}

.delete-button {
  background: rgba(239, 68, 68, 0.08);
  color: #f87171;
  border: 1px solid rgba(239, 68, 68, 0.2);
}

button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.empty-state {
  padding: 60px 24px;
  text-align: center;
  color: #94a3b8;
}

.empty-state h2 {
  color: #f1f5f9;
}

.empty-state button {
  margin-top: 20px;
}

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.65);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  z-index: 1000;
}

.modal-card {
  width: 440px;
  max-width: 100%;
  max-height: 90vh;
  overflow-y: auto;
  background: #151e2d;
  border: 1px solid #334155;
  border-radius: 16px;
  padding: 28px;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 24px;
}

.modal-header h2 {
  margin: 0;
  color: #f1f5f9;
}

.close-button {
  background: transparent;
  border: none;
  color: #94a3b8;
  cursor: pointer;
}

.form-item {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-bottom: 20px;
  color: #cbd5e1;
}

.form-item input,
.form-item select {
  width: 100%;
  box-sizing: border-box;
  padding: 12px;
  background: #0b1120;
  border: 1px solid #334155;
  border-radius: 8px;
  color: #f1f5f9;
  font-size: 15px;
  outline: none;
}

.form-item input:focus,
.form-item select:focus {
  border-color: #2dd4bf;
}

.form-note {
  font-size: 13px;
  color: #94a3b8;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 26px;
}

.error-message,
.success-message {
  padding: 14px 18px;
  border-radius: 8px;
}

.error-message {
  color: #fca5a5;
  background: rgba(239, 68, 68, 0.1);
}

.success-message {
  color: #5eead4;
  background: rgba(45, 212, 191, 0.1);
}

@media (max-width: 650px) {
  .plans-header {
    align-items: flex-start;
    flex-direction: column;
  }

  .summary-grid {
    grid-template-columns: 1fr;
  }
}
</style>