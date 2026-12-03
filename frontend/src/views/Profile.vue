<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'

import {
  UserRound,
  Save,
  RotateCcw,
  Info
} from 'lucide-vue-next'

import type { UserInfo } from '../types'

import { mockUser } from '../api/mock'

import {
  getUser,
  updateUser
} from '../api/user'

import { IS_MOCK_MODE } from '../config/runtime'

const USER_ID = 1
const STORAGE_KEY = 'fitvision_user_profile'

const loading = ref(false)
const saving = ref(false)
const errorMessage = ref('')
const successMessage = ref('')
const loaded = ref(IS_MOCK_MODE)

const form = reactive<UserInfo>({
  id: USER_ID,
  name: '',
  age: 0,
  height_cm: 0,
  weight_kg: 0
})

const original = ref<UserInfo | null>(null)

// 填充表单
function fillForm(user: UserInfo) {
  Object.assign(form, user)

  original.value = { ...user }
}

// 加载个人资料
async function loadProfile() {
  loading.value = true
  errorMessage.value = ''
  successMessage.value = ''

  try {
    if (IS_MOCK_MODE) {
      const saved = localStorage.getItem(STORAGE_KEY)

      if (saved) {
        fillForm(JSON.parse(saved))
      } else {
        fillForm(mockUser)
      }
    } else {
      const user = await getUser(USER_ID)

      fillForm(user)
    }

    loaded.value = true
  } catch (error) {
    errorMessage.value =
      error instanceof Error
        ? error.message
        : '个人资料加载失败'
  } finally {
    loading.value = false
  }
}

// 表单校验
function validateForm(): boolean {
  errorMessage.value = ''

  if (!form.name.trim()) {
    errorMessage.value = '请输入用户姓名'
    return false
  }

  if (
    !Number.isInteger(form.age) ||
    form.age <= 0
  ) {
    errorMessage.value = '请输入有效年龄'
    return false
  }

  if (
    !Number.isFinite(form.height_cm) ||
    form.height_cm <= 0
  ) {
    errorMessage.value = '请输入有效身高'
    return false
  }

  if (
    !Number.isFinite(form.weight_kg) ||
    form.weight_kg <= 0
  ) {
    errorMessage.value = '请输入有效体重'
    return false
  }

  return true
}

// 保存个人资料
async function saveProfile() {
  if (saving.value || !loaded.value) return

  successMessage.value = ''

  if (!validateForm()) return

  saving.value = true

  const data = {
    name: form.name.trim(),
    age: form.age,
    height_cm: form.height_cm,
    weight_kg: form.weight_kg
  }

  try {
    if (IS_MOCK_MODE) {
      const user = {
        id: USER_ID,
        ...data
      }

      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify(user)
      )

      fillForm(user)
    } else {
      const user = await updateUser(
        USER_ID,
        data
      )

      fillForm(user)
    }

    successMessage.value = '个人资料保存成功'
  } catch (error) {
    errorMessage.value =
      error instanceof Error
        ? error.message
        : '个人资料保存失败'
  } finally {
    saving.value = false
  }
}

// 恢复修改前的数据
function resetForm() {
  if (original.value) {
    Object.assign(form, original.value)
  }

  errorMessage.value = ''
  successMessage.value = ''
}

onMounted(() => {
  void loadProfile()
})
</script>

<template>
  <div class="profile-page">

    <header>
      <h1 class="page-heading">
        个人资料
      </h1>

      <p class="page-description">
        查看和管理个人基本信息
      </p>
    </header>

    <div class="mode-notice">
      <Info :size="18" />

      <span v-if="IS_MOCK_MODE">
        当前为模拟模式，请使用虚构测试资料。
      </span>

      <span v-else>
        当前为后端接口模式。
      </span>
    </div>

    <div v-if="loading" class="card">
      正在加载个人资料……
    </div>

    <div v-if="errorMessage" class="error-message">
      {{ errorMessage }}

      <button
        v-if="!loaded"
        class="secondary-button"
        @click="loadProfile"
      >
        重新加载
      </button>
    </div>

    <div
      v-if="successMessage"
      class="success-message"
    >
      {{ successMessage }}
    </div>

    <section v-if="loaded" class="profile-grid">

      <!-- 用户信息卡片 -->
      <div class="card user-card">

        <div class="avatar">
          <UserRound :size="54" />
        </div>

        <h2>{{ original?.name }}</h2>

        <p>FitVision 用户</p>

        <div class="user-id">
          用户编号：{{ form.id }}
        </div>

      </div>

      <!-- 资料编辑 -->
      <div class="card form-card">

        <h2>基本信息</h2>

        <p class="form-description">
          编辑并保存用户资料
        </p>

        <form @submit.prevent="saveProfile">

          <div class="form-grid">

            <label class="form-item">
              <span>用户姓名</span>

              <input
                v-model="form.name"
                type="text"
                maxlength="50"
                placeholder="请输入姓名"
              />
            </label>

            <label class="form-item">
              <span>年龄</span>

              <input
                v-model.number="form.age"
                type="number"
                min="1"
                step="1"
              />
            </label>

            <label class="form-item">
              <span>身高（cm）</span>

              <input
                v-model.number="form.height_cm"
                type="number"
                min="0.1"
                step="0.1"
              />
            </label>

            <label class="form-item">
              <span>体重（kg）</span>

              <input
                v-model.number="form.weight_kg"
                type="number"
                min="0.1"
                step="0.1"
              />
            </label>

          </div>

          <div class="form-actions">

            <button
              type="submit"
              class="btn-primary"
              :disabled="saving"
            >
              <Save :size="18" />

              {{ saving ? '正在保存…' : '保存资料' }}
            </button>

            <button
              type="button"
              class="secondary-button"
              :disabled="saving"
              @click="resetForm"
            >
              <RotateCcw :size="18" />
              重置修改
            </button>

          </div>

        </form>

      </div>

    </section>

  </div>
</template>

<style scoped>
.profile-page {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.mode-notice {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 18px;
  color: #67e8f9;
  background: rgba(45, 212, 191, 0.08);
  border: 1px solid rgba(45, 212, 191, 0.2);
  border-radius: 10px;
}

.profile-grid {
  display: grid;
  grid-template-columns: 280px 1fr;
  gap: 24px;
  align-items: start;
}

.user-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 36px 24px;
  text-align: center;
}

.avatar {
  width: 110px;
  height: 110px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(45, 212, 191, 0.12);
  color: #2dd4bf;
  margin-bottom: 18px;
}

.user-card h2 {
  margin: 0 0 8px;
  color: #f1f5f9;
}

.user-card p {
  color: #94a3b8;
}

.user-id {
  margin-top: 20px;
  padding: 10px 16px;
  border-radius: 8px;
  background: #0b1120;
  color: #94a3b8;
  font-size: 14px;
}

.form-card h2 {
  margin: 0;
  color: #f1f5f9;
}

.form-description {
  color: #94a3b8;
  margin: 10px 0 28px;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 24px;
}

.form-item {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.form-item span {
  color: #cbd5e1;
  font-size: 14px;
}

.form-item input {
  width: 100%;
  box-sizing: border-box;
  background: #0b1120;
  color: #f1f5f9;
  border: 1px solid #334155;
  border-radius: 8px;
  padding: 13px 14px;
  font-size: 15px;
  outline: none;
}

.form-item input:focus {
  border-color: #2dd4bf;
}

.form-actions {
  display: flex;
  gap: 12px;
  margin-top: 32px;
}

.secondary-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 11px 18px;
  border: 1px solid #334155;
  background: #1e293b;
  color: #e2e8f0;
  border-radius: 8px;
  cursor: pointer;
}

.secondary-button:hover {
  background: #334155;
}

button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.error-message,
.success-message {
  padding: 14px 18px;
  border-radius: 8px;
}

.error-message {
  background: rgba(239, 68, 68, 0.1);
  color: #fca5a5;
  border: 1px solid rgba(239, 68, 68, 0.25);
}

.success-message {
  background: rgba(45, 212, 191, 0.1);
  color: #5eead4;
  border: 1px solid rgba(45, 212, 191, 0.25);
}

@media (max-width: 900px) {
  .profile-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 600px) {
  .form-grid {
    grid-template-columns: 1fr;
  }

  .form-actions {
    flex-wrap: wrap;
  }
}
</style>