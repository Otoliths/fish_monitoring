<template>
  <div class="snapshot-panel tech-panel">
    <div class="hud-corners"></div>
    <div class="scan-line-effect"></div>

    <div class="tech-panel__header">
      <span class="tech-panel__title">智能事件快照</span>
      <span class="snapshot-count">{{ displaySnapshots.length }}</span>
    </div>

    <div v-if="displaySnapshots.length === 0" class="empty-state">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1" width="36" height="36" class="empty-state__icon">
        <rect x="2" y="2" width="20" height="20" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/>
        <path d="M2 16l5-4 3 3 4-5 5 6"/>
      </svg>
      <span class="empty-state__text">等待快照生成</span>
      <span class="empty-state__hint">检测到目标后将自动保存快照</span>
    </div>

    <div v-else class="snapshots-scroll">
      <!-- Hero + compact layout: first card large, rest in row -->
      <template v-for="(snap, i) in displaySnapshots" :key="snap.key">
        <!-- Hero card (first only) -->
        <div
          v-if="i === 0"
          class="snapshot-card snapshot-card--hero"
          @click="openDetail(snap)"
        >
          <div class="snapshot-card__media">
            <div class="snapshot-card__visual" :style="{ borderColor: speciesColor(snap.species) }">
              <div class="snapshot-card__scanline"></div>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1" width="36" height="36" class="snapshot-card__fish-icon" :style="{ color: speciesColor(snap.species) }">
                <path d="M12 4c-2 0-5 2-6 6 0 2 1 3 2 4l-1 3 3-1c1 1 2 1 3 1s2 0 3-1l3 1-1-3c1-1 2-3 2-5-1-4-5-5-8-5z"/>
                <circle cx="9" cy="10" r="1" fill="currentColor"/><circle cx="14" cy="10" r="1" fill="currentColor"/>
              </svg>
              <div class="snapshot-card__bbox" :style="{ borderColor: speciesColor(snap.species) }">
                <span class="snapshot-card__bbox-label">{{ snap.species }}</span>
              </div>
            </div>
            <div class="snapshot-card__tags">
              <span class="snapshot-card__tag tag-detected"><span class="tag-dot"></span>DETECTED</span>
              <span v-if="snap.confidence < 0.7" class="snapshot-card__tag tag-lowconf">LOW CONF</span>
            </div>
          </div>
          <div class="snapshot-card__info">
            <div class="snapshot-card__header">
              <span class="snapshot-card__species">
                <span class="snapshot-card__sdot" :style="{ background: speciesColor(snap.species) }"></span>
                {{ snap.species }}
              </span>
              <span class="snapshot-card__conf" :class="confClass(snap.confidence)">{{ (snap.confidence * 100).toFixed(0) }}%</span>
            </div>
            <div class="snapshot-card__meta">
              <span class="snapshot-card__camera">{{ snap.camera_name || '鱼道摄像头' }}</span>
              <span class="snapshot-card__time">{{ relativeTime(snap.timestamp) }}</span>
            </div>
          </div>
        </div>

        <!-- Sub cards row -->
        <div v-if="i === 1" class="snapshot-sub-row">
          <div
            v-for="sub in displaySnapshots.slice(1, 4)"
            :key="sub.key"
            class="snapshot-card snapshot-card--sub"
            @click="openDetail(sub)"
          >
            <div class="snapshot-card__media">
              <div class="snapshot-card__visual" :style="{ borderColor: speciesColor(sub.species) }">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1" width="18" height="18" class="snapshot-card__fish-icon" :style="{ color: speciesColor(sub.species) }">
                  <path d="M12 4c-2 0-5 2-6 6 0 2 1 3 2 4l-1 3 3-1c1 1 2 1 3 1s2 0 3-1l3 1-1-3c1-1 2-3 2-5-1-4-5-5-8-5z"/>
                  <circle cx="9" cy="10" r="1" fill="currentColor"/><circle cx="14" cy="10" r="1" fill="currentColor"/>
                </svg>
                <div class="snapshot-card__bbox" :style="{ borderColor: speciesColor(sub.species) }">
                  <span class="snapshot-card__bbox-label">{{ sub.species }}</span>
                </div>
              </div>
              <div class="snapshot-card__tags">
                <span class="snapshot-card__tag tag-detected"><span class="tag-dot"></span>DETECTED</span>
              </div>
            </div>
            <div class="snapshot-card__info">
              <div class="snapshot-card__header">
                <span class="snapshot-card__species">
                  <span class="snapshot-card__sdot" :style="{ background: speciesColor(sub.species) }"></span>
                  {{ sub.species }}
                </span>
                <span class="snapshot-card__conf" :class="confClass(sub.confidence)">{{ (sub.confidence * 100).toFixed(0) }}%</span>
              </div>
              <span class="snapshot-card__time">{{ relativeTime(sub.timestamp) }}</span>
            </div>
          </div>

          <!-- Empty fillers -->
          <div
            v-for="n in (3 - Math.min(displaySnapshots.length - 1, 3))"
            :key="'es-' + n"
            class="snapshot-card snapshot-card--sub snapshot-card--empty"
          >
            <div class="snapshot-card__media">
              <div class="snapshot-card__visual snapshot-card__visual--empty">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1" width="16" height="16" opacity="0.1">
                  <rect x="2" y="2" width="20" height="20" rx="2"/>
                  <circle cx="8.5" cy="8.5" r="1.5"/><circle cx="15.5" cy="8.5" r="1.5"/>
                </svg>
              </div>
            </div>
          </div>
        </div>
      </template>
    </div>

    <!-- ===== Detail Drawer ===== -->
    <Teleport to="body">
      <div v-if="detailVisible && detailItem" class="snapshot-overlay" @click.self="detailVisible = false">
        <div class="snapshot-detail">
          <button class="snapshot-detail__close" @click="detailVisible = false">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18">
              <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
            </svg>
          </button>

          <div class="snapshot-detail__img-area">
            <div class="snapshot-detail__visual" :style="{ borderColor: speciesColor(detailItem.species) }">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1" width="48" height="48" :style="{ color: speciesColor(detailItem.species) }">
                <path d="M12 4c-2 0-5 2-6 6 0 2 1 3 2 4l-1 3 3-1c1 1 2 1 3 1s2 0 3-1l3 1-1-3c1-1 2-3 2-5-1-4-5-5-8-5z"/>
                <circle cx="9" cy="10" r="1.5" fill="currentColor"/>
                <circle cx="14" cy="10" r="1.5" fill="currentColor"/>
              </svg>
              <div class="snapshot-detail__bbox" :style="{ borderColor: speciesColor(detailItem.species) }">
                <span>{{ detailItem.species }}</span>
              </div>
            </div>
          </div>

          <div class="snapshot-detail__info">
            <h3 class="snapshot-detail__species" :style="{ color: speciesColor(detailItem.species) }">
              {{ detailItem.species }}
            </h3>
            <div class="snapshot-detail__grid">
              <div class="snapshot-detail__item">
                <label>置信度</label>
                <span :class="confClass(detailItem.confidence)">{{ (detailItem.confidence * 100).toFixed(1) }}%</span>
              </div>
              <div class="snapshot-detail__item">
                <label>检测时间</label>
                <span>{{ formatFullTime(detailItem.timestamp) }}</span>
              </div>
              <div class="snapshot-detail__item">
                <label>摄像头</label>
                <span>{{ detailItem.camera_name || '鱼道摄像头' }}</span>
              </div>
              <div class="snapshot-detail__item">
                <label>跟踪 ID</label>
                <span class="mono">{{ detailItem.track_id || '--' }}</span>
              </div>
              <div class="snapshot-detail__item">
                <label>体长</label>
                <span>{{ detailItem.length_cm ? detailItem.length_cm + ' cm' : '--' }}</span>
              </div>
              <div class="snapshot-detail__item">
                <label>事件标签</label>
                <span class="snapshot-card__tag tag-detected" style="display:inline-flex">
                  <span class="tag-dot"></span>DETECTED
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { speciesColor } from '../utils/speciesColors'

interface SnapshotItem {
  species: string
  confidence: number
  timestamp?: string
  camera_name?: string
  track_id?: number
  length_cm?: number
}

const props = defineProps<{
  snapshots: SnapshotItem[]
}>()

defineEmits<{
  'show-detail': [snap: SnapshotItem]
}>()

// --- Detail modal state ---
const detailVisible = ref(false)
const detailItem = ref<SnapshotItem | null>(null)

// Show detail on click (intercept emit to use our modal)
const displaySnapshots = computed(() => {
  return props.snapshots.slice(0, 6).map((s, i) => ({
    ...s,
    key: `${s.species}-${s.timestamp}-${i}`,
  }))
})

// --- Confidence class ---
function confClass(conf: number): string {
  if (conf >= 0.85) return 'conf-high'
  if (conf >= 0.7) return 'conf-mid'
  return 'conf-low'
}

// --- Time helpers ---
function relativeTime(ts?: string): string {
  if (!ts) return '--'
  try {
    const now = Date.now()
    const t = new Date(ts).getTime()
    const diff = Math.floor((now - t) / 1000)

    if (diff < 10) return '刚刚'
    if (diff < 60) return `${diff}秒前`
    if (diff < 3600) return `${Math.floor(diff / 60)}分钟前`
    if (diff < 86400) return `${Math.floor(diff / 3600)}小时前`
    return new Date(ts).toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' })
  } catch {
    return '--'
  }
}

function formatFullTime(ts?: string): string {
  if (!ts) return '--'
  try {
    return new Date(ts).toLocaleString('zh-CN', {
      year: 'numeric', month: '2-digit', day: '2-digit',
      hour: '2-digit', minute: '2-digit', second: '2-digit',
    })
  } catch {
    return ts
  }
}

function openDetail(snap: SnapshotItem) {
  detailItem.value = snap
  detailVisible.value = true
}
</script>

<style lang="scss" scoped>
.snapshot-panel {
  flex: 1.3;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.snapshot-count {
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
  color: var(--accent-cyan);
  font-weight: 600;
  background: rgba(0, 212, 255, 0.08);
  padding: 2px 8px;
  border-radius: 3px;
}

.snapshots-scroll {
  overflow-y: auto;
  flex: 1;
  min-height: 0;
  padding: 6px 8px;
  display: flex;
  flex-direction: column;
  gap: 6px;

  &::-webkit-scrollbar { width: 3px; }
  &::-webkit-scrollbar-track { background: transparent; }
  &::-webkit-scrollbar-thumb { background: rgba(0, 150, 255, 0.12); border-radius: 2px; }
}

// ========================
// Hero card — full width
// ========================
.snapshot-card--hero {
  .snapshot-card__media {
    aspect-ratio: 16 / 9;
  }
  .snapshot-card__fish-icon {
    width: 36px;
    height: 36px;
  }
}

// ========================
// Sub-row — 3 cards side by side
// ========================
.snapshot-sub-row {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 6px;
}

// ========================
// Snapshot Card base
// ========================
.snapshot-card {
  background: rgba(0, 0, 0, 0.25);
  border: 1px solid rgba(0, 150, 255, 0.08);
  border-radius: 6px;
  overflow: hidden;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);

  &:hover {
    border-color: rgba(0, 212, 255, 0.35);
    box-shadow: 0 4px 20px rgba(0, 150, 255, 0.12);
    transform: translateY(-2px);

    .snapshot-card__visual {
      transform: scale(1.05);
    }
  }

  &--empty {
    cursor: default;
    border-style: dashed;
    border-color: rgba(255, 255, 255, 0.04);
    opacity: 0.25;

    &:hover {
      border-color: rgba(255, 255, 255, 0.06);
      box-shadow: none;
      transform: none;
      .snapshot-card__visual { transform: none; }
    }
  }

  // --- Media ---
  &__media {
    position: relative;
    aspect-ratio: 16 / 10;
    overflow: hidden;
    background: #000;
  }

  &__visual {
    width: 100%;
    height: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    background: radial-gradient(ellipse at center, rgba(0, 212, 255, 0.06), transparent 70%);
    border: 1px solid rgba(0, 150, 255, 0.2);
    position: relative;
    transition: transform 0.4s ease;

    &--empty {
      border: 1px solid rgba(255, 255, 255, 0.03);
      background: transparent;
    }
  }

  &__scanline {
    position: absolute;
    inset: 0;
    background: linear-gradient(to bottom, transparent 50%, rgba(0, 212, 255, 0.02) 50%);
    background-size: 100% 4px;
    pointer-events: none;
    opacity: 0.5;
  }

  &__fish-icon {
    opacity: 0.5;
  }

  // Detection box overlay
  &__bbox {
    position: absolute;
    top: 18%;
    left: 18%;
    right: 22%;
    bottom: 30%;
    border: 1.5px solid rgba(0, 212, 255, 0.4);
    border-radius: 3px;
    pointer-events: none;
  }

  &__bbox-label {
    position: absolute;
    top: -16px;
    left: -1px;
    font-size: 8px;
    color: #fff;
    background: rgba(0, 0, 0, 0.7);
    padding: 1px 4px;
    border-radius: 2px;
    white-space: nowrap;
    font-family: 'JetBrains Mono', monospace;
  }

  // AI tags
  &__tags {
    position: absolute;
    top: 5px;
    left: 5px;
    display: flex;
    gap: 3px;
  }

  &__tag {
    font-size: 7px;
    padding: 2px 5px;
    border-radius: 2px;
    font-weight: 600;
    font-family: 'JetBrains Mono', monospace;
    letter-spacing: 0.3px;
    display: flex;
    align-items: center;
    gap: 3px;

    &.tag-detected {
      background: rgba(0, 255, 136, 0.15);
      color: var(--accent-green);
      border: 1px solid rgba(0, 255, 136, 0.3);
    }

    &.tag-lowconf {
      background: rgba(255, 170, 0, 0.15);
      color: var(--accent-yellow);
      border: 1px solid rgba(255, 170, 0, 0.3);
    }
  }

  .tag-dot {
    width: 4px;
    height: 4px;
    border-radius: 50%;
    background: currentColor;
    flex-shrink: 0;
  }

  // Info area
  &__info {
    padding: 7px 9px;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  &__header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  &__species {
    display: flex;
    align-items: center;
    gap: 4px;
    font-size: 11px;
    font-weight: 500;
    color: var(--text-primary);
  }

  &__sdot {
    width: 5px;
    height: 5px;
    border-radius: 50%;
    flex-shrink: 0;
  }

  &__conf {
    font-family: 'JetBrains Mono', monospace;
    font-size: 10px;
    font-weight: 500;

    &.conf-high { color: var(--accent-green); }
    &.conf-mid  { color: var(--accent-cyan); }
    &.conf-low  { color: var(--accent-yellow); }
  }

  &__meta {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  &__camera {
    font-size: 9px;
    color: var(--text-secondary);
    opacity: 0.6;
  }

  &__time {
    font-size: 9px;
    color: var(--text-secondary);
    font-family: 'JetBrains Mono', monospace;
    opacity: 0.5;
  }
}

// ========================
// Detail Drawer Overlay
// ========================
.snapshot-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.7);
  backdrop-filter: blur(8px);
  z-index: 2000;
  display: flex;
  align-items: center;
  justify-content: center;
}

.snapshot-detail {
  background: rgba(10, 22, 40, 0.95);
  border: 1px solid rgba(0, 150, 255, 0.2);
  border-radius: 10px;
  width: 560px;
  max-height: 80vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  position: relative;
  box-shadow:
    0 0 40px rgba(0, 150, 255, 0.15),
    0 20px 60px rgba(0, 0, 0, 0.5);

  &__close {
    position: absolute;
    top: 10px;
    right: 10px;
    z-index: 10;
    background: rgba(0, 0, 0, 0.5);
    border: 1px solid rgba(255, 255, 255, 0.15);
    color: var(--text-secondary);
    width: 32px;
    height: 32px;
    border-radius: 6px;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    transition: all 0.2s;

    &:hover {
      color: #fff;
      border-color: rgba(255, 255, 255, 0.35);
      background: rgba(0, 0, 0, 0.7);
    }
  }

  &__img-area {
    background: #000;
    aspect-ratio: 16 / 10;
    display: flex;
    align-items: center;
    justify-content: center;
    border-bottom: 1px solid rgba(0, 150, 255, 0.1);
  }

  &__visual {
    width: 100%;
    height: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    background: radial-gradient(ellipse at center, rgba(0, 212, 255, 0.08), transparent 70%);
    border: 1px solid rgba(0, 150, 255, 0.2);
    position: relative;
  }

  &__bbox {
    position: absolute;
    top: 25%;
    left: 25%;
    right: 28%;
    bottom: 32%;
    border: 2px solid rgba(0, 212, 255, 0.5);
    border-radius: 4px;
    pointer-events: none;

    span {
      position: absolute;
      top: -20px;
      left: -2px;
      font-size: 10px;
      color: #fff;
      background: rgba(0, 0, 0, 0.75);
      padding: 2px 6px;
      border-radius: 3px;
      white-space: nowrap;
      font-family: 'JetBrains Mono', monospace;
    }
  }

  &__info {
    padding: 20px;
  }

  &__species {
    font-size: 18px;
    font-weight: 600;
    margin: 0 0 14px;
  }

  &__grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
  }

  &__item {
    display: flex;
    flex-direction: column;
    gap: 3px;

    label {
      font-size: 10px;
      color: var(--text-secondary);
      text-transform: uppercase;
      letter-spacing: 0.5px;
    }

    span {
      font-size: 14px;
      color: var(--text-primary);
      font-weight: 500;

      &.mono { font-family: 'JetBrains Mono', monospace; font-size: 13px; }
      &.conf-high { color: var(--accent-green); }
      &.conf-mid  { color: var(--accent-cyan); }
      &.conf-low  { color: var(--accent-yellow); }
    }
  }
}
</style>
