<template>
  <div class="detection-table panel-card glow-border">
    <div class="table-header">
      <span class="panel-title">实时监测记录</span>
      <span class="record-count">{{ detections.length }} records</span>
    </div>
    <div class="scroll-container">
      <table>
        <thead>
          <tr>
            <th>时间</th>
            <th>站点</th>
            <th>物种</th>
            <th>置信度</th>
            <th>体长(cm)</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(d, i) in displayList" :key="(d.track_id || 0) + '-' + i" class="det-row" :class="{ 'flash-new': isFlashing(d) }">
            <td class="time-cell">{{ formatTime(d.timestamp) }}</td>
            <td class="site-cell">{{ d.camera_name || '--' }}</td>
            <td>
              <span class="species-dot" :style="{ background: speciesColor(d.species) }"></span>
              {{ d.species }}
            </td>
            <td>{{ Math.round(d.confidence * 100) }}%</td>
            <td>{{ d.length_cm > 0 ? d.length_cm : '--' }}</td>
          </tr>
          <tr v-if="displayList.length === 0">
            <td colspan="5" class="empty-row">等待监测数据...</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { speciesColor } from '../utils/speciesColors'

const props = defineProps<{
  detections: Array<{
    track_id: number
    species: string
    confidence: number
    length_cm: number
    timestamp?: string
    camera_name?: string
  }>
}>()

const displayList = computed(() => props.detections.slice(-20).reverse())

// Row flash animation for new detections
const flashKeys = ref(new Set<string>())
let prevLen = 0
watch(() => props.detections.length, (len) => {
  if (len > prevLen) {
    const newItems = props.detections.slice(prevLen)
    newItems.forEach(d => {
      const key = `${(d as any).track_id || 0}-${d.timestamp || ''}`
      flashKeys.value = new Set([...flashKeys.value, key])
      setTimeout(() => {
        flashKeys.value = new Set([...flashKeys.value].filter(k => k !== key))
      }, 600)
    })
  }
  prevLen = len
})

function isFlashing(d: any): boolean {
  const key = `${(d.track_id || 0)}-${d.timestamp || ''}`
  return flashKeys.value.has(key)
}

function formatTime(ts?: string): string {
  if (!ts) return '--'
  try {
    const d = new Date(ts)
    const pad = (n: number) => String(n).padStart(2, '0')
    const y = d.getFullYear()
    const m = pad(d.getMonth() + 1)
    const day = pad(d.getDate())
    const h = pad(d.getHours())
    const min = pad(d.getMinutes())
    const s = pad(d.getSeconds())
    return `${y}-${m}-${day} ${h}:${min}:${s}`
  } catch {
    return ts
  }
}
</script>

<style lang="scss" scoped>
.detection-table {
  padding: 12px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
}

.table-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  flex-shrink: 0;
}

.record-count {
  font-size: 12px;
  color: var(--text-secondary);
}

.scroll-container {
  max-height: 130px;
  overflow-y: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}

thead th {
  position: sticky;
  top: 0;
  background: var(--bg-secondary);
  color: var(--accent-cyan);
  padding: 8px 6px;
  text-align: left;
  font-weight: normal;
  font-size: 12px;
  border-bottom: 1px solid rgba(0, 150, 255, 0.2);
}

tbody td {
  padding: 6px 6px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
}

.det-row {
  animation: fadeIn 0.3s ease;

  &.flash-new {
    animation: fadeIn 0.3s ease, rowFlash 0.6s ease;
  }
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateX(-10px); }
  to { opacity: 1; transform: translateX(0); }
}

@keyframes rowFlash {
  0% { background: rgba(0, 255, 136, 0.15); }
  100% { background: transparent; }
}

.species-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 6px;
}

.time-cell {
  color: var(--text-secondary);
  font-size: 12px;
}

.site-cell {
  color: var(--text-secondary);
  font-size: 12px;
}

.empty-row {
  text-align: center;
  color: var(--text-secondary);
  padding: 20px;
}
</style>
