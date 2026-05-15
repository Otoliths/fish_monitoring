<template>
  <div class="app-shell">
    <aside class="sidebar" :class="{ hidden: app.sidebarHidden }">
      <div class="logo">
        <span class="logo-icon">🐟</span>
        <span class="logo-text">Fish Monitor</span>
      </div>
      <nav class="nav-menu">
        <router-link
          v-for="item in navItems"
          :key="item.path"
          :to="item.path"
          class="nav-item"
          :class="{ active: $route.path === item.path }"
        >
          <el-icon><component :is="item.icon" /></el-icon>
          <span>{{ item.label }}</span>
        </router-link>
      </nav>
      <div class="sidebar-footer">
        <div class="status-dot" :class="{ online: connected }"></div>
        <span>{{ connected ? 'AI Online' : 'Disconnected' }}</span>
      </div>
    </aside>

    <!-- Floating toggle when sidebar is hidden -->
    <button
      v-if="app.sidebarHidden"
      class="sidebar-float-btn"
      @click="app.toggleSidebar()"
      title="显示导航栏"
    >
      <el-icon :size="18"><Expand /></el-icon>
    </button>

    <main class="main-content" :class="{ full: app.sidebarHidden }">
      <router-view />
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue'
import {
  Monitor, Bell, Odometer, Expand,
  Connection, Box,
} from '@element-plus/icons-vue'
import { useDetectionStore } from './stores/detection'
import { useAppStore } from './stores/app'
import { useWebSocket } from './composables/useWebSocket'

const store = useDetectionStore()
const app = useAppStore()
const { connect } = useWebSocket()

const connected = computed(() => store.connected)

const navItems = [
  { path: '/dashboard', label: '监控大屏', icon: Monitor },
  { path: '/data-access', label: '数据接入', icon: Connection },
  { path: '/algorithm-repository', label: '算法仓库', icon: Box },
  { path: '/alarms', label: '告警记录', icon: Bell },
  { path: '/system', label: '系统监控', icon: Odometer },
]

onMounted(() => {
  connect()
})
</script>

<style lang="scss" scoped>
.app-shell {
  display: flex;
  width: 100vw;
  height: 100vh;
}

.sidebar {
  width: 200px;
  min-width: 200px;
  background: linear-gradient(180deg, #0d1f35 0%, #0a1628 100%);
  border-right: 1px solid var(--border-accent);
  display: flex;
  flex-direction: column;
  padding: 0;
  transition: width 0.3s ease, min-width 0.3s ease, opacity 0.3s ease;
  overflow: hidden;

  &.hidden {
    width: 0;
    min-width: 0;
    border-right: none;
    opacity: 0;
  }
}

.logo {
  padding: 20px 16px;
  display: flex;
  align-items: center;
  gap: 10px;
  border-bottom: 1px solid rgba(0, 150, 255, 0.2);
  white-space: nowrap;
  .logo-icon { font-size: 24px; }
  .logo-text { font-size: 16px; font-weight: bold; color: var(--accent-cyan); }
}

.nav-menu {
  flex: 1;
  padding: 12px 0;
  overflow-y: auto;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 20px;
  color: var(--text-secondary);
  text-decoration: none;
  font-size: 14px;
  transition: all 0.2s;
  border-left: 3px solid transparent;
  white-space: nowrap;

  &:hover {
    color: var(--text-primary);
    background: rgba(0, 150, 255, 0.1);
  }

  &.active {
    color: var(--accent-cyan);
    background: rgba(0, 150, 255, 0.15);
    border-left-color: var(--accent-cyan);
  }
}

.sidebar-footer {
  padding: 12px 20px;
  border-top: 1px solid rgba(0, 150, 255, 0.2);
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--text-secondary);
  white-space: nowrap;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #f00;
  flex-shrink: 0;
  &.online { background: #0f0; box-shadow: 0 0 6px #0f0; }
}

/* Floating restore button */
.sidebar-float-btn {
  position: fixed;
  top: 50%;
  left: 4px;
  transform: translateY(-50%);
  z-index: 1000;
  width: 28px;
  height: 56px;
  border-radius: 0 6px 6px 0;
  background: rgba(0, 150, 255, 0.25);
  border: 1px solid rgba(0, 150, 255, 0.4);
  color: var(--accent-cyan);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;

  &:hover {
    background: rgba(0, 150, 255, 0.45);
    border-color: var(--accent-cyan);
    left: 6px;
  }
}

.main-content {
  flex: 1;
  overflow: hidden;
  padding: 20px;
  background: var(--bg-primary);
  min-width: 0;
  display: flex;
  flex-direction: column;
  transition: padding 0.3s ease;

  &.full {
    padding-left: 8px;
  }
}
</style>
