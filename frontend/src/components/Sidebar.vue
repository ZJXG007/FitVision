
<script setup lang="ts">
import { useRoute } from 'vue-router'
import {
  Activity,
  LayoutDashboard,
  UserRound,
  Dumbbell,
  ScanLine,
  Trophy,
  History,
  ClipboardList
} from 'lucide-vue-next'

const route = useRoute()

const menus = [
  { name: '系统首页', path: '/', icon: LayoutDashboard },
  { name: '个人资料', path: '/profile', icon: UserRound },
  { name: '训练计划', path: '/plans', icon:ClipboardList},
  { name: '动作选择', path: '/exercise', icon: Dumbbell },
  { name: '实时训练', path: '/training', icon: ScanLine },
  { name: '训练结果', path: '/result', icon: Trophy },
  { name: '历史记录', path: '/history', icon: History }
]
</script>

<template>
  <aside class="sidebar">
    <div class="brand">
      <div class="brand-icon">
        <Activity :size="28" />
      </div>

      <div>
        <h1>FitVision</h1>
        <p>AI 智能姿态评估</p>
      </div>
    </div>

    <div class="menu-title">WORKSPACE</div>

    <nav class="navigation">
      <RouterLink
        v-for="menu in menus"
        :key="menu.path"
        :to="menu.path"
        class="nav-item"
        :class="{ active: route.path === menu.path }"
      >
        <component :is="menu.icon" :size="20" />
        <span>{{ menu.name }}</span>
      </RouterLink>
    </nav>

    <div class="sidebar-footer">
      <span class="status-dot"></span>
      FitVision v1.0
    </div>
  </aside>
</template>

<style scoped>
.sidebar {
  width: 240px;
  height: 100vh;
  background: #111b2c;
  border-right: 1px solid #263449;
  display: flex;
  flex-direction: column;
  position: fixed;
  top: 0;
  left: 0;
  padding: 26px 16px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 0 8px;
  margin-bottom: 45px;
}

.brand-icon {
  width: 46px;
  height: 46px;
  background: #2dd4bf;
  color: #0b1120;
  border-radius: 12px;
  display: grid;
  place-items: center;
  flex-shrink: 0;
}

.brand h1 {
  font-size: 23px;
  color: #f1f5f9;
  margin: 0;
}

.brand p {
  font-size: 11px;
  color: #94a3b8;
  margin-top: 5px;
}

.menu-title {
  font-size: 11px;
  letter-spacing: 2px;
  color: #64748b;
  margin: 0 12px 16px;
}

.navigation {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 13px;
  padding: 14px 16px;
  color: #94a3b8;
  border-radius: 9px;
  text-decoration: none;
  font-size: 14px;
  transition: 0.2s;
}

.nav-item:hover {
  color: #f1f5f9;
  background: #1e293b;
}

.nav-item.active {
  color: #2dd4bf;
  background: rgba(45, 212, 191, 0.12);
  box-shadow: inset 3px 0 0 #2dd4bf;
}

.sidebar-footer {
  margin-top: auto;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 15px 10px;
  color: #64748b;
  font-size: 12px;
}

.status-dot {
  width: 8px;
  height: 8px;
  background: #2dd4bf;
  border-radius: 50%;
  box-shadow: 0 0 10px #2dd4bf;
}
</style>

