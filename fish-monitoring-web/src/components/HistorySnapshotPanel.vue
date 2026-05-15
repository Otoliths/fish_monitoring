<template>
  <div class="history-panel tech-panel">
    <div class="hud-corners"></div>
    <div class="scan-line-effect"></div>

    <div class="tech-panel__header">
      <span class="tech-panel__title">历史快照</span>
      <span class="history-count">{{ displayAlarms.length }}</span>
    </div>

    <div v-if="displayAlarms.length === 0" class="empty-state">
      <el-icon :size="32" class="empty-state__icon"><Bell /></el-icon>
      <span class="empty-state__text">暂无告警</span>
      <span class="empty-state__hint">系统运行正常，告警事件将在此显示</span>
    </div>

    <div v-else class="history-scroll">
      <!-- Hero card: first alarm -->
      <div
        class="hero-card"
        :class="'hero-card--' + displayAlarms[0].level"
        @click="$emit('show-alarm-detail', displayAlarms[0])"
      >
        <div class="hero-card__media">
          <img
            v-if="displayAlarms[0].has_snapshot"
            :src="`/api/alarms/${displayAlarms[0].id}/snapshot`"
            class="hero-card__img"
            @error="(e: Event) => { (e.target as HTMLImageElement).style.display = 'none' }"
          />
          <div v-else class="hero-card__img hero-card__img--placeholder">
            <el-icon :size="28"><WarningFilled /></el-icon>
          </div>
          <div class="hero-card__overlay">
            <div class="hero-card__header">
              <span class="hero-card__species">{{ displayAlarms[0].species }}</span>
              <span class="hero-card__level" :class="'level-' + displayAlarms[0].level">
                {{ displayAlarms[0].level_text || displayAlarms[0].level }}
              </span>
            </div>
            <div class="hero-card__meta">
              <span>{{ displayAlarms[0].camera_name || '--' }}</span>
              <span>{{ formatTime(displayAlarms[0].alarm_time) }}</span>
            </div>
          </div>
        </div>
        <div class="hero-card__actions">
          <button class="hero-card__action" @click.stop="$emit('show-alarm-detail', displayAlarms[0])">查看详情</button>
        </div>
      </div>

      <!-- Sub-cards: remaining alarms -->
      <div v-if="displayAlarms.length > 1" class="sub-list">
        <div
          v-for="alarm in displayAlarms.slice(1)"
          :key="alarm.id"
          class="sub-card"
          :class="'sub-card--' + alarm.level"
          @click="$emit('show-alarm-detail', alarm)"
        >
          <div class="sub-card__thumb">
            <img
              v-if="alarm.has_snapshot"
              :src="`/api/alarms/${alarm.id}/snapshot`"
              class="sub-card__img"
              loading="lazy"
              @error="(e: Event) => { (e.target as HTMLImageElement).style.display = 'none' }"
            />
            <div v-else class="sub-card__img sub-card__img--placeholder">
              <el-icon :size="14"><WarningFilled /></el-icon>
            </div>
          </div>
          <div class="sub-card__body">
            <div class="sub-card__header">
              <span class="sub-card__species">{{ alarm.species }}</span>
              <span class="sub-card__level" :class="'level-' + alarm.level">
                {{ alarm.level_text || alarm.level }}
              </span>
            </div>
            <span class="sub-card__meta">
              {{ alarm.camera_name || '--' }} · {{ formatTime(alarm.alarm_time) }}
            </span>
            <button class="sub-card__action" @click.stop="$emit('show-alarm-detail', alarm)">查看</button>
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
  'show-alarm-detail': [alarm: AlarmItem]
}>()

const displayAlarms = computed(() => props.alarms.slice(0, 6))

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
.history-panel {
  flex: 2;
  min-height: 0;
  height: 100%;
}

.history-count {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--accent-red);
  font-weight: 600;
  background: rgba(255, 68, 85, 0.08);
  padding: 2px 8px;
  border-radius: 3px;
}

.history-scroll {
  flex: 1;
  min-height: 0;
  padding: 6px 8px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  overflow-y: auto;
}

// ========================
// Hero card — fixed proportion of panel height
// ========================
.hero-card {
  flex: 0 0 40%;
  min-height: 120px;
  display: flex;
  flex-direction: column;
  background: rgba(0, 0, 0, 0.3);
  border: 1px solid rgba(0, 150, 255, 0.06);
  border-radius: 6px;
  overflow: hidden;
  cursor: pointer;
  transition: all 0.25s;

  &:hover {
    border-color: rgba(0, 212, 255, 0.18);
    box-shadow: 0 0 12px rgba(0, 150, 255, 0.06);
  }

  &--critical { border-color: rgba(255, 68, 85, 0.18); }
  &--warning  { border-color: rgba(255, 170, 0, 0.18); }
  &--info     { border-color: rgba(68, 136, 255, 0.18); }

  &__media {
    position: relative;
    flex: 1;
    min-height: 0;
    background: #000;
    overflow: hidden;
  }

  &__img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;

    &--placeholder {
      display: flex;
      align-items: center;
      justify-content: center;
      background: rgba(0, 0, 0, 0.4);
      color: var(--text-secondary);
      opacity: 0.25;
    }
  }

  &__overlay {
    position: absolute;
    bottom: 0;
    left: 0;
    right: 0;
    padding: 20px 10px 8px;
    background: linear-gradient(transparent, rgba(0, 0, 0, 0.85));
    display: flex;
    flex-direction: column;
    gap: 3px;
  }

  &__header {
    display: flex;
    align-items: center;
    gap: 6px;
  }

  &__species {
    font-size: 13px;
    font-weight: 600;
    color: #fff;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__level {
    font-size: 9px;
    padding: 1px 5px;
    border-radius: 2px;
    font-weight: 500;
    flex-shrink: 0;

    &.level-critical { color: var(--accent-red); background: rgba(255, 68, 85, 0.2); }
    &.level-warning  { color: var(--accent-yellow); background: rgba(255, 170, 0, 0.2); }
    &.level-info     { color: #4488ff; background: rgba(68, 136, 255, 0.2); }
  }

  &__meta {
    display: flex;
    gap: 8px;
    font-size: 10px;
    color: rgba(255, 255, 255, 0.55);
    font-family: 'JetBrains Mono', monospace;
  }

  &__actions {
    padding: 6px 10px;
    display: flex;
    gap: 4px;
    flex-shrink: 0;
  }

  &__action {
    font-size: 10px;
    padding: 2px 10px;
    border-radius: 3px;
    border: 1px solid rgba(0, 212, 255, 0.25);
    background: transparent;
    color: var(--accent-cyan);
    cursor: pointer;
    transition: all 0.2s;

    &:hover {
      background: rgba(0, 212, 255, 0.12);
      border-color: var(--accent-cyan);
    }
  }
}

// ========================
// Sub list — fills remaining space, cards evenly distributed
// ========================
.sub-list {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
  justify-content: space-between;
}

.sub-card {
  flex: 1;
  min-height: 54px;
  display: flex;
  gap: 6px;
  padding: 5px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 4px;
  border: 1px solid rgba(0, 150, 255, 0.05);
  border-left-width: 2px;
  cursor: pointer;
  transition: all 0.2s;

  &:hover {
    background: rgba(0, 150, 255, 0.04);
  }

  &--critical { border-left-color: var(--accent-red); }
  &--warning  { border-left-color: var(--accent-yellow); }
  &--info     { border-left-color: #4488ff; }

  &__thumb {
    width: 36%;
    flex-shrink: 0;
    border-radius: 3px;
    overflow: hidden;
    background: rgba(0, 0, 0, 0.3);
  }

  &__img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;

    &--placeholder {
      display: flex;
      align-items: center;
      justify-content: center;
      color: var(--text-secondary);
      opacity: 0.2;
    }
  }

  &__body {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 1px;
    justify-content: center;
    overflow: hidden;
  }

  &__header {
    display: flex;
    align-items: center;
    gap: 4px;
  }

  &__species {
    font-size: 11px;
    font-weight: 500;
    color: var(--text-primary);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__level {
    font-size: 8px;
    padding: 0 4px;
    border-radius: 2px;
    font-weight: 500;
    flex-shrink: 0;

    &.level-critical { color: var(--accent-red); background: rgba(255, 68, 85, 0.15); }
    &.level-warning  { color: var(--accent-yellow); background: rgba(255, 170, 0, 0.15); }
    &.level-info     { color: #4488ff; background: rgba(68, 136, 255, 0.15); }
  }

  &__meta {
    font-size: 9px;
    color: var(--text-secondary);
    font-family: 'JetBrains Mono', monospace;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  &__action {
    font-size: 9px;
    padding: 0 6px;
    border-radius: 2px;
    border: 1px solid rgba(0, 150, 255, 0.15);
    background: transparent;
    color: var(--text-secondary);
    cursor: pointer;
    transition: all 0.2s;
    align-self: flex-start;
    margin-top: 2px;

    &:hover {
      background: rgba(0, 150, 255, 0.12);
      color: var(--accent-cyan);
      border-color: var(--accent-cyan);
    }
  }
}

// ========================
// Responsive
// ========================
@media (max-width: 1500px) {
  .sub-card__thumb {
    width: 34%;
  }
}
</style>
