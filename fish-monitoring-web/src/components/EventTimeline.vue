<template>
  <div class="event-timeline-panel tech-panel">
    <div class="hud-corners"></div>
    <div class="scan-line-effect"></div>

    <div class="tech-panel__header">
      <span class="tech-panel__title">最近事件</span>
      <span class="event-count">{{ eventItems.length }}</span>
    </div>

    <div v-if="eventItems.length === 0" class="empty-state">
      <el-icon :size="32" class="empty-state__icon"><Clock /></el-icon>
      <span class="empty-state__text">暂无事件</span>
      <span class="empty-state__hint">等待检测信号...</span>
    </div>

    <div v-else class="events-scroll" ref="scrollRef">
      <div class="event-timeline">
        <div
          v-for="evt in eventItems"
          :key="evt.key"
          class="event-timeline__item"
          :class="[
            eventClass(evt),
            { 'flash-new': flashKeys.has(evt.key) }
          ]"
        >
          <div class="event-timeline__content">
            <div class="event-timeline__header">
              <span class="event-timeline__species">{{ evt.species }}</span>
              <span class="event-timeline__badge" :class="eventBadgeClass(evt)">
                {{ eventBadgeText(evt) }}
              </span>
            </div>
            <span class="event-timeline__time">{{ formatTime(evt.timestamp) }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick } from 'vue'
import { Clock } from '@element-plus/icons-vue'

interface EventItem {
  species: string
  timestamp: string
  key: string
}

const props = defineProps<{
  events: EventItem[]
  flashKeys: Set<string>
}>()

const scrollRef = ref<HTMLDivElement | null>(null)

const eventItems = computed(() => props.events.slice(0, 8))

function eventClass(_evt: EventItem): string {
  return 'event-timeline__item--detection'
}

function eventBadgeText(_evt: EventItem): string {
  return '检测'
}

function eventBadgeClass(_evt: EventItem): string {
  return 'badge-detection'
}

function formatTime(ts?: string): string {
  if (!ts) return '--:--:--'
  try {
    return new Date(ts).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
  } catch {
    return ts
  }
}

// Auto-scroll to top on new events (latest at top)
watch(() => props.events.length, async () => {
  await nextTick()
  if (scrollRef.value) {
    scrollRef.value.scrollTop = 0
  }
})
</script>

<style lang="scss" scoped>
.event-timeline-panel {
  min-height: 140px;
  flex: 1;
}

.event-count {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--accent-cyan);
  font-weight: 600;
  background: rgba(0, 212, 255, 0.08);
  padding: 2px 8px;
  border-radius: 3px;
}

.events-scroll {
  overflow-y: auto;
  flex: 1;
  min-height: 0;
  padding: 8px 12px;

  &::-webkit-scrollbar { width: 4px; }
  &::-webkit-scrollbar-track { background: transparent; }
  &::-webkit-scrollbar-thumb { background: rgba(0, 150, 255, 0.2); border-radius: 2px; }
}

.event-timeline {
  position: relative;
  padding-left: 16px;

  &::before {
    content: '';
    position: absolute;
    left: 5px;
    top: 4px;
    bottom: 4px;
    width: 1px;
    background: linear-gradient(to bottom, rgba(0, 212, 255, 0.25), transparent);
  }

  &__item {
    position: relative;
    padding: 4px 0 5px 14px;
    font-size: 11px;

    &::before {
      content: '';
      position: absolute;
      left: -12px;
      top: 7px;
      width: 7px;
      height: 7px;
      border-radius: 50%;
      border: 1.5px solid var(--accent-cyan);
      background: var(--bg-primary);
    }

    &--detection::before { border-color: var(--accent-cyan); }
    &--warning::before   { border-color: var(--accent-yellow); }
    &--critical::before  { border-color: var(--accent-red); background: rgba(255, 68, 85, 0.15); }
    &--recovery::before  { border-color: var(--accent-green); }
    &--system::before    { border-color: var(--text-secondary); }
  }

  &__content {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
    padding: 4px 8px;
    background: rgba(0, 0, 0, 0.15);
    border-radius: 3px;
    border: 1px solid rgba(255, 255, 255, 0.03);
  }

  &__header {
    display: flex;
    align-items: center;
    gap: 6px;
  }

  &__species {
    color: var(--text-primary);
    font-size: 12px;
  }

  &__badge {
    font-size: 9px;
    padding: 1px 5px;
    border-radius: 2px;

    &.badge-detection { color: var(--accent-cyan); background: rgba(0, 212, 255, 0.1); }
    &.badge-warning   { color: var(--accent-yellow); background: rgba(255, 170, 0, 0.1); }
    &.badge-critical  { color: var(--accent-red); background: rgba(255, 68, 85, 0.1); }
    &.badge-recovery  { color: var(--accent-green); background: rgba(0, 255, 136, 0.1); }
    &.badge-system    { color: var(--text-secondary); background: rgba(255, 255, 255, 0.06); }
  }

  &__time {
    font-size: 10px;
    color: var(--text-secondary);
    font-family: 'JetBrains Mono', monospace;
    flex-shrink: 0;
  }
}

// Subtle flash for new events (override global)
.flash-new {
  animation: eventHighlight 0.6s ease;
}

@keyframes eventHighlight {
  0% { background: rgba(0, 212, 255, 0.12); }
  100% { background: transparent; }
}
</style>
