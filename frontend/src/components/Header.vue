<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { UserRound } from 'lucide-vue-next'

import { mockUser } from '../api/mock'
import { IS_MOCK_MODE } from '../config/runtime'

import {
  connectionText,
  connectionColor
} from '../stores/connection'

const route = useRoute()

const titles: Record<string, string> = {
  '/': '系统首页',
  '/profile': '个人资料',
  '/plans': '训练计划',
  '/exercise': '动作选择',
  '/training': '实时训练',
  '/result': '训练结果',
  '/history': '历史记录'
}

const pageTitle = computed(() => {
  return titles[route.path] || 'FitVision'
})
</script>

<template>
  <header class="header">

    <div class="page-title">
      {{ pageTitle }}
    </div>

    <div class="header-right">

      <!-- 动态连接状态 -->
      <div class="system-status">

        <span
          class="status-dot"
          :style="{
            backgroundColor: connectionColor,
            boxShadow: '0 0 10px ' + connectionColor
          }"
        ></span>

        <span
          :style="{
            color: connectionColor
          }"
        >
          {{ connectionText }}
        </span>

      </div>

      <div class="separator"></div>

      <!-- 用户信息 -->
      <div class="user-info">

        <div class="avatar">
          <UserRound :size="21" />
        </div>

        <div>

          <div class="username">
            {{
              IS_MOCK_MODE
                ? mockUser.name
                : 'FitVision 用户'
            }}
          </div>

          <div class="user-role">
            {{
              IS_MOCK_MODE
                ? '模拟用户'
                : '真实模式'
            }}
          </div>

        </div>

      </div>

    </div>

  </header>
</template>

<style scoped>
.header {
  height: 76px;
  background: #111b2c;
  border-bottom: 1px solid #263449;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 30px;
}

.page-title {
  font-size: 21px;
  font-weight: 600;
  color: #f1f5f9;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 22px;
}

.system-status {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  white-space: nowrap;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
  transition: background-color 0.3s;
}

.separator {
  width: 1px;
  height: 32px;
  background: #334155;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.avatar {
  width: 42px;
  height: 42px;
  border-radius: 50%;
  background: #253449;
  color: #2dd4bf;
  display: grid;
  place-items: center;
}

.username {
  color: #e2e8f0;
  font-size: 14px;
}

.user-role {
  font-size: 11px;
  color: #64748b;
  margin-top: 4px;
}
</style>