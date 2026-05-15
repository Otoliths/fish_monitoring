<template>
  <div class="alert-panel tech-panel">
    <div class="hud-corners"></div>
    <div class="scan-line-effect"></div>

    <div class="tech-panel__header">
      <span class="tech-panel__title">告警缩略图</span>
      <span class="alert-count">{{ displayAlarms.length }}</span>
    </div>

    <div v-if="displayAlarms.length === 0" class="empty-state">
      <el-icon :size="32" class="empty-state__icon"><Bell /></el-icon>
      <span class="empty-state__text">暂无告警</span>
      <span class="empty-state__hint">系统运行正常，告警事件将在此显示</span>
    </div>

    <div v-else class="alerts-scroll">
      <div
        v-for="alarm in displayAlarms"
        :key="alarm.id"
        class="alert-card"
        :class="'alert-card--' + alarm.level"
        @click="$emit('show-detail', alarm)"
      >
        <img
          v-if="alarm.has_snapshot"
          :src="`/api/alarms/${alarm.id}/snapshot`"
          class="alert-card__thumb"
          loading="lazy"
          @error="(e: Event) => { (e.target as HTMLImageElement).style.display = 'none' }"
        />
        <div v-else class="alert-card__thumb alert-card__thumb--placeholder">
          <el-icon :size="16"><WarningFilled /></el-icon>
        </div>

        <div class="alert-card__body">
          <div class="alert-card__header">
            <span class="alert-card__species">{{ alarm.species }}</span>
            <span class="alert-card__level" :class="'level-' + alarm.level">
              {{ alarm.level_text || alarm.level }}
            </span>
          </div>
          <span class="alert-card__meta">
            {{ alarm.camera_name || '--' }} · {{ formatTime(alarm.alarm_time) }}
          </span>
          <div class="alert-card__actions">
            <button class="alert-card__action" @click.stop="$emit('show-detail', alarm)">查看</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Bell, WarningFilled } from '@element-plus/icons-vue'

interface AlarmItem {
  id: number
  species: string
  level: 'critical' | 'warning' | 'info'
  level_text?: string
  has_snapshot: boolean
  alarm_time?: string
  camera_name?: string
  confidence?: number
}

const props = defineProps<{
  alarms: AlarmItem[]
}>()

defineEmits<{
  'show-detail': [alarm: AlarmItem]
}>()

const displayAlarms = computed(() => props.alarms.slice(0, 4))

function formatTime(ts?: string): string {
  if (!ts) return '--:--'
  try {
    return new Date(ts).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
  } catch {
    return '--:--'
  }
}
</script>

<style lang="scss" scoped>
.alert-panel {
  flex-shrink: 0;
}

.alert-count {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--accent-red);
  font-weight: 600;
  background: rgba(255, 68, 85, 0.08);
  padding: 2px 8px;
  border-radius: 3px;
}

.alerts-scroll {
  overflow-y: auto;
  flex: 1;
  min-height: 0;
  padding: 8px;
  display: flex;
  flex-direction: column;
  gap: 6px;

  &::-webkit-scrollbar { width: 4px; }
  &::-webkit-scrollbar-track { background: transparent; }
  &::-webkit-scrollbar-thumb { background: rgba(0, 150, 255, 0.2); border-radius: 2px; }
}

.alert-card {
  display: flex;
  gap: 8px;
  padding: 8px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 4px;
  border: 1px solid rgba(0, 150, 255, 0.1);
  border-left-width: 2px;
  transition: all 0.2s;
  cursor: pointer;

  &:hover {
    background: rgba(0, 150, 255, 0.06);
    border-color: rgba(0, 150, 255, 0.25);
    border-left-width: 2px;
  }

  &--critical { border-left-color: var(--accent-red); }
  &--warning  { border-left-color: var(--accent-yellow); }
  &--info     { border-left-color: #4488ff; }

  &__thumb {
    width: 56px;
    height: 42px;
    border-radius: 3px;
    object-fit: cover;
    flex-shrink: 0;
    background: rgba(0, 0, 0, 0.3);

    &--placeholder {
      display: flex;
      align-items: center;
      justify-content: center;
      color: var(--text-secondary);
      opacity: 0.3;
    }
  }

  &__body {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  &__header {
    display: flex;
    align-items: center;
    gap: 6px;
  }

  &__species {
    font-size: 12px;
    font-weight: 500;
    color: var(--text-primary);
  }

  &__level {
    font-size: 9px;
    padding: 1px 5px;
    border-radius: 2px;
    font-weight: 500;

    &.level-critical { color: var(--accent-red); background: rgba(255, 68, 85, 0.15); }
    &.level-warning  { color: var(--accent-yellow); background: rgba(255, 170, 0, 0.15); }
    &.level-info     { color: #4488ff; background: rgba(68, 136, 255, 0.15); }
  }

  &__meta {
    font-size: 10px;
    color: var(--text-secondary);
    font-family: 'JetBrains Mono', monospace;
  }

  &__actions {
    display: flex;
    gap: 4px;
    margin-top: 3px;
  }

  &__action {
    font-size: 10px;
    padding: 1px 8px;
    border-radius: 3px;
    border: 1px solid rgba(0, 150, 255, 0.2);
    background: transparent;
    color: var(--text-secondary);
    cursor: pointer;
    transition: all 0.2s;

    &:hover {
      background: rgba(0, 150, 255, 0.15);
      color: var(--accent-cyan);
      border-color: var(--accent-cyan);
    }
  }
}
</style>
