<template>
  <div class="record-table tech-panel">
    <div class="hud-corners"></div>
    <div class="scan-line-effect"></div>

    <div class="tech-panel__header">
      <span class="tech-panel__title">实时监测记录</span>
      <span class="record-count">{{ displayList.length }}</span>
    </div>

    <div v-if="displayList.length === 0" class="empty-state">
      <el-icon :size="32" class="empty-state__icon"><DataBoard /></el-icon>
      <span class="empty-state__text">等待 AI 识别结果</span>
      <span class="empty-state__hint">检测到目标后将实时写入记录</span>
    </div>

    <div v-else class="table-scroll">
      <table class="tech-table">
        <thead>
          <tr>
            <th>时间</th>
            <th>站点</th>
            <th>物种</th>
            <th style="text-align:right">置信度</th>
            <th style="text-align:right">体长(cm)</th>
            <th style="text-align:center">截图</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="(d, idx) in displayList"
            :key="recordKey(d, idx)"
            :class="{ 'flash-new': isFlashing(d) }"
          >
            <td class="cell-time">{{ formatTime(d.timestamp) }}</td>
            <td class="cell-site">{{ d.camera_name || '--' }}</td>
            <td>
              <span class="species-dot" :style="{ background: speciesColor(d.species) }"></span>
              {{ d.species }}
            </td>
            <td style="text-align:right">
              <span class="confidence-tag" :class="confidenceClass(d.confidence)">
                {{ (d.confidence * 100).toFixed(0) }}%
              </span>
            </td>
            <td style="text-align:right">{{ d.length_cm > 0 ? d.length_cm.toFixed(1) : '--' }}</td>
            <td style="text-align:center">
              <el-icon :size="14" class="snap-icon" title="暂无截图"><Picture /></el-icon>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { DataBoard, Picture } from '@element-plus/icons-vue'
import { speciesColor } from '../utils/speciesColors'

interface Detection {
  track_id: number
  species: string
  confidence: number
  bbox: number[]
  length_cm: number
  timestamp?: string
  camera_name?: string
}

const props = defineProps<{
  detections: Detection[]
}>()

const displayList = computed(() => props.detections.slice(-20).reverse())

// Flash tracking
const flashKeys = ref<Set<string>>(new Set())
let prevLen = 0

function recordKey(d: Detection, idx: number): string {
  return `${d.track_id}-${d.timestamp}-${idx}`
}

function isFlashing(d: Detection): boolean {
  return flashKeys.value.has(d.track_id + '-' + d.timestamp)
}

function confidenceClass(conf: number): string {
  if (conf >= 0.9) return 'confidence-tag--high'
  if (conf >= 0.7) return 'confidence-tag--medium'
  return 'confidence-tag--low'
}

function formatTime(ts?: string): string {
  if (!ts) return '--:--:--'
  try {
    const d = new Date(ts)
    const pad = (n: number) => String(n).padStart(2, '0')
    return `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
  } catch {
    return ts.split(' ').pop() || ts
  }
}

watch(() => props.detections.length, (newLen) => {
  if (newLen > prevLen && props.detections.length > 0) {
    const newItems = props.detections.slice(prevLen - newLen)
    const newKeys = new Set<string>()
    for (const d of newItems) {
      newKeys.add(d.track_id + '-' + d.timestamp)
    }
    flashKeys.value = newKeys
    setTimeout(() => { flashKeys.value = new Set() }, 800)
  }
  prevLen = newLen
})
</script>

<style lang="scss" scoped>
.record-table {
  flex-shrink: 0;
  min-height: 120px;
  max-height: 210px;
}

.record-count {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--accent-cyan);
  font-weight: 600;
  background: rgba(0, 212, 255, 0.08);
  padding: 2px 8px;
  border-radius: 3px;
}

.table-scroll {
  overflow-y: auto;
  flex: 1;
  min-height: 0;

  &::-webkit-scrollbar { width: 4px; }
  &::-webkit-scrollbar-track { background: transparent; }
  &::-webkit-scrollbar-thumb { background: rgba(0, 150, 255, 0.2); border-radius: 2px; }
}

.cell-time {
  color: var(--text-secondary);
  font-size: 10px;
}

.cell-site {
  color: var(--text-secondary);
  font-size: 10px;
  max-width: 80px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.species-dot {
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  margin-right: 5px;
  vertical-align: middle;
}

.snap-icon {
  color: var(--text-secondary);
  opacity: 0.4;
  cursor: default;
}

// Override shared tech-table for restrained hover and uniform rows
.tech-table {
  th, td {
    line-height: 1.4;
  }

  tbody tr {
    height: 28px;

    &:hover {
      background: rgba(0, 150, 255, 0.03);
    }
  }
}
</style>
