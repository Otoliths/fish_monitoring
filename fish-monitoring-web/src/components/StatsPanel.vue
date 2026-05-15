<template>
  <div class="stats-panel tech-panel">
    <div class="hud-corners"></div>
    <div class="scan-line-effect"></div>

    <div class="tech-panel__header">
      <span class="tech-panel__title">结果统计</span>
      <div class="time-switcher">
        <button
          v-for="opt in timeOptions"
          :key="opt.value"
          class="time-btn"
          :class="{ active: timeRange === opt.value }"
          @click="$emit('update:timeRange', opt.value)"
        >
          {{ opt.label }}
        </button>
      </div>
    </div>

    <div class="stats-scroll">
      <!-- ===== 2×2 KPI Cards ===== -->
      <div class="kpi-grid">
        <div class="kpi-card">
          <div class="kpi-card__glow"></div>
          <div class="kpi-card__icon kpi-card__icon--cyan">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="18" height="18">
              <path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10 10-4.5 10-10S17.5 2 12 2z"/>
              <circle cx="8.5" cy="9.5" r="1.5"/><circle cx="15.5" cy="9.5" r="1.5"/>
              <circle cx="12" cy="12" r="1"/><circle cx="9" cy="14" r="1.2"/><circle cx="15" cy="14" r="1.2"/>
            </svg>
          </div>
          <div class="kpi-card__body">
            <span class="kpi-card__label">检测物种数</span>
            <span class="kpi-card__value">{{ metricTotalSpecies }}<small class="kpi-card__unit"> 种</small></span>
          </div>
        </div>

        <div class="kpi-card">
          <div class="kpi-card__glow kpi-card__glow--green"></div>
          <div class="kpi-card__icon kpi-card__icon--green">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="18" height="18">
              <path d="M3 12h4l2-6 3 12 3-6 2 6h4"/>
            </svg>
          </div>
          <div class="kpi-card__body">
            <span class="kpi-card__label">个体总数</span>
            <span class="kpi-card__value kpi-card__value--green">{{ metricTotalIndividuals }}</span>
          </div>
        </div>

        <div class="kpi-card">
          <div class="kpi-card__glow kpi-card__glow--blue"></div>
          <div class="kpi-card__icon kpi-card__icon--blue">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="18" height="18">
              <rect x="2" y="5" width="16" height="13" rx="2"/>
              <polygon points="18,9 22,7 22,17 18,15"/>
            </svg>
          </div>
          <div class="kpi-card__body">
            <span class="kpi-card__label">在线摄像头</span>
            <span class="kpi-card__value kpi-card__value--blue">{{ onlineCameraCount }}<small class="kpi-card__unit"> / {{ totalCameraCount }}</small></span>
          </div>
        </div>

        <div class="kpi-card">
          <div class="kpi-card__glow" :class="aiGlowClass"></div>
          <div class="kpi-card__icon" :class="aiIconClass">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="18" height="18">
              <rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/>
              <rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>
            </svg>
          </div>
          <div class="kpi-card__body">
            <span class="kpi-card__label">AI 推理状态</span>
            <span class="kpi-card__value kpi-card__value--status" :class="aiValueClass">{{ aiStatusLabel }}</span>
            <span class="kpi-card__trend">
              <span class="kpi-card__pulse-dot" :class="aiPulseClass"></span>
              <span class="kpi-card__fps" v-if="fps > 0">{{ fps }} FPS</span>
            </span>
          </div>
        </div>
      </div>

      <!-- ===== Trend Charts — vertical 3-row mini chart stack ===== -->
      <div class="trend-stack">
        <div class="trend-card">
          <span class="trend-card__title">物种趋势</span>
          <VChart v-if="speciesTypesOption" class="trend-card__chart" :option="speciesTypesOption" autoresize />
        </div>
        <div class="trend-card">
          <span class="trend-card__title">数量趋势</span>
          <VChart v-if="totalCountOption" class="trend-card__chart" :option="totalCountOption" autoresize />
        </div>
        <div class="trend-card">
          <span class="trend-card__title">置信度</span>
          <VChart v-if="confidenceOption" class="trend-card__chart" :option="confidenceOption" autoresize />
        </div>
      </div>

      <!-- ===== TOP Species Ranking ===== -->
      <div class="ranking-section">
        <div class="ranking-header">
          <span class="ranking-title">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="12" height="12" class="ranking-icon">
              <path d="M6 12l4-8 4 6 4-4 4 8H6z"/>
            </svg>
            TOP 物种排名
          </span>
        </div>

        <div v-if="top5Species.length === 0" class="empty-state" style="min-height:60px">
          <span class="empty-state__text">暂未检测到数据</span>
        </div>

        <div v-else class="ranking-list">
          <div
            v-for="(item, i) in top5Species"
            :key="item.species"
            class="ranking-item"
            :style="{ '--rank-color': rankColor(i) }"
          >
            <span class="ranking-item__rank" :class="{ 'top-3': i < 3 }">{{ i + 1 }}</span>
            <span class="ranking-item__name">{{ item.species }}</span>
            <div class="ranking-item__track">
              <div
                class="ranking-item__fill"
                :style="{
                  width: Math.max(item.percentage, 3) + '%',
                  background: `linear-gradient(90deg, ${rankColor(i)}, ${rankColor(i)}44)`
                }"
              ></div>
            </div>
            <span class="ranking-item__count">{{ item.count }}</span>
            <span class="ranking-item__pct">{{ item.percentage }}%</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import VChart from 'vue-echarts'
import { useDetectionStore } from '../stores/detection'

const detectionStore = useDetectionStore()

interface TimeOption {
  label: string
  value: string
}

const props = defineProps<{
  speciesTypesOption: any
  totalCountOption: any
  ratioBarOption: any
  targetChartOption: any | null
  targetSpecies: string[]
  allSpecies: string[]
  timeOptions: TimeOption[]
  timeRange: string
  speciesList: { species: string; count: number }[]
  onlineCameraCount: number
  totalCameraCount: number
  aiStatus: 'idle' | 'detecting' | 'error' | 'offline'
  fps: number
}>()

defineEmits<{
  'update:timeRange': [value: string]
  'update:targetSpecies': [value: string[]]
}>()

const metricTotalSpecies = computed(() => props.speciesList.length || 0)
const metricTotalIndividuals = computed(() =>
  (props.speciesList || []).reduce((sum, s) => sum + s.count, 0)
)

const aiStatusLabel = computed(() => {
  if (!detectionStore.connected) return '离线'
  if (props.aiStatus === 'detecting') return '检测中'
  if (props.aiStatus === 'error') return '异常'
  return '待机'
})

const aiValueClass = computed(() => {
  if (props.aiStatus === 'detecting') return 'kpi-card__value--green'
  if (props.aiStatus === 'error') return 'kpi-card__value--red'
  return 'kpi-card__value--blue'
})
const aiIconClass = computed(() => {
  if (props.aiStatus === 'detecting') return 'kpi-card__icon--green'
  if (props.aiStatus === 'error') return 'kpi-card__icon--red'
  return 'kpi-card__icon--blue'
})
const aiGlowClass = computed(() => {
  if (props.aiStatus === 'detecting') return 'kpi-card__glow--green'
  if (props.aiStatus === 'error') return 'kpi-card__glow--red'
  return 'kpi-card__glow--blue'
})
const aiPulseClass = computed(() => {
  if (props.aiStatus === 'detecting') return 'pulse-on'
  if (props.aiStatus === 'error') return 'pulse-error'
  return 'pulse-off'
})

// Confidence trend chart option
const confidenceOption = computed(() => {
  const history = detectionStore.detectionHistory
  if (history.length === 0) return null
  const chunkSize = Math.max(1, Math.floor(history.length / 8))
  const data: number[] = []
  const labels: string[] = []
  for (let i = 0; i < history.length; i += chunkSize) {
    const chunk = history.slice(i, i + chunkSize)
    const avg = chunk.reduce((s, d) => s + d.confidence, 0) / chunk.length
    const ts = chunk[0].timestamp || ''
    labels.push(new Date(ts).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' }))
    data.push(+(avg * 100).toFixed(1))
  }
  return makeMiniChartOption(data, labels, '#ffaa00')
})

function makeMiniChartOption(data: number[], labels: string[], color: string) {
  return {
    grid: { top: 4, right: 6, bottom: 16, left: 32 },
    tooltip: { trigger: 'axis' as const },
    xAxis: {
      type: 'category' as const,
      data: labels,
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: '#667788', fontSize: 9, interval: 'auto' as const },
    },
    yAxis: {
      type: 'value' as const,
      axisLabel: { color: '#667788', fontSize: 9, margin: 2 },
      splitLine: { lineStyle: { color: 'rgba(255,255,255,0.02)' } },
    },
    series: [{
      type: 'line',
      data,
      smooth: true,
      symbol: 'none',
      lineStyle: { color, width: 2 },
      areaStyle: {
        color: {
          type: 'linear' as const, x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [
            { offset: 0, color: color + '22' },
            { offset: 1, color: 'transparent' },
          ],
        },
      },
    }],
  }
}

const top5Species = computed(() => {
  const list = props.speciesList || []
  const total = list.reduce((s, i) => s + i.count, 0)
  return list.slice(0, 5).map(item => ({
    ...item,
    percentage: total > 0 ? +(item.count / total * 100).toFixed(1) : 0,
  }))
})

const rankColors = ['#00d4ff', '#00ff88', '#ffaa00', '#c084fc', '#f472b6']
function rankColor(i: number): string { return rankColors[i] || '#8899bb' }
</script>

<style lang="scss" scoped>
.stats-panel {
  height: 100%;
  min-height: 0;
}

.stats-scroll {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow-y: auto;
  overflow-x: hidden;
  padding: 6px 8px 8px;

  &::-webkit-scrollbar { width: 3px; }
  &::-webkit-scrollbar-track { background: transparent; }
  &::-webkit-scrollbar-thumb { background: rgba(0, 150, 255, 0.15); border-radius: 2px; }
}

.time-switcher {
  display: flex;
  background: rgba(0, 0, 0, 0.3);
  border-radius: 4px;
  border: 1px solid rgba(0, 150, 255, 0.12);
  overflow: hidden;
}
.time-btn {
  padding: 3px 8px;
  font-size: 10px;
  background: transparent;
  border: none;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all 0.2s;
  font-family: 'JetBrains Mono', monospace;
  &:hover { color: var(--text-primary); background: rgba(0, 150, 255, 0.06); }
  &.active {
    background: rgba(0, 150, 255, 0.18);
    color: var(--accent-cyan);
    font-weight: 500;
  }
}

// ========================
// KPI 2×2 grid
// ========================
.kpi-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 6px;
  flex-shrink: 0;
  margin-bottom: 8px;
}

.kpi-card {
  position: relative;
  background: rgba(0, 0, 0, 0.28);
  border: 1px solid rgba(0, 150, 255, 0.1);
  border-radius: 6px;
  padding: 8px 10px;
  display: flex;
  align-items: center;
  gap: 8px;
  overflow: hidden;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  min-height: 52px;

  &:hover {
    border-color: rgba(0, 150, 255, 0.25);
    transform: translateY(-1px);
    box-shadow: 0 4px 16px rgba(0, 150, 255, 0.08);
  }

  &__glow {
    position: absolute;
    top: -16px; right: -16px;
    width: 48px; height: 48px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(0, 212, 255, 0.06), transparent);
    pointer-events: none;
    &--green { background: radial-gradient(circle, rgba(0, 255, 136, 0.06), transparent); }
    &--blue  { background: radial-gradient(circle, rgba(68, 136, 255, 0.06), transparent); }
    &--red   { background: radial-gradient(circle, rgba(255, 68, 85, 0.06), transparent); }
  }

  &__icon {
    width: 30px; height: 30px;
    border-radius: 6px;
    display: flex; align-items: center; justify-content: center;
    flex-shrink: 0;
    svg { width: 16px; height: 16px; }
    &--cyan  { background: rgba(0, 212, 255, 0.1); color: var(--accent-cyan); }
    &--green { background: rgba(0, 255, 136, 0.1); color: var(--accent-green); }
    &--blue  { background: rgba(68, 136, 255, 0.1); color: #4488ff; }
    &--red   { background: rgba(255, 68, 85, 0.1); color: var(--accent-red); }
  }

  &__body {
    display: flex; flex-direction: column; justify-content: center;
    min-width: 0; flex: 1; gap: 1px;
  }

  &__label {
    font-size: 10px;
    color: var(--text-secondary);
    letter-spacing: 0.3px;
  }

  &__value {
    font-size: clamp(22px, 2.5vw, 26px);
    font-weight: 700;
    font-family: 'JetBrains Mono', monospace;
    color: var(--accent-cyan);
    line-height: 1.15;
    &--green { color: var(--accent-green); text-shadow: 0 0 12px rgba(0, 255, 136, 0.25); }
    &--blue  { color: #4488ff; }
    &--red   { color: var(--accent-red); }
    &--status { font-size: clamp(18px, 2vw, 22px); }
  }

  &__unit {
    font-size: 10px;
    color: var(--text-secondary);
    font-weight: 400;
  }

  &__trend {
    display: flex; align-items: center; gap: 5px;
  }

  &__pulse-dot {
    width: 6px; height: 6px; border-radius: 50%;
    &.pulse-on { background: var(--accent-green); box-shadow: 0 0 8px var(--accent-green); animation: kpiPulse 1.5s infinite; }
    &.pulse-error { background: var(--accent-red); box-shadow: 0 0 8px var(--accent-red); animation: kpiPulse 1s infinite; }
    &.pulse-off { background: #556; }
  }

  &__fps {
    font-size: 9px; color: var(--text-secondary); font-family: 'JetBrains Mono', monospace;
  }
}

@keyframes kpiPulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.35; }
}

// ========================
// Trend stack — vertical 3-row mini chart stack
// ========================
.trend-stack {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 5px;
  margin-bottom: 8px;
}

.trend-card {
  flex: 1;
  min-height: 72px;
  background: rgba(0, 0, 0, 0.18);
  border: 1px solid rgba(0, 150, 255, 0.06);
  border-radius: 4px;
  padding: 4px 6px 2px;
  width: 100%;
  display: flex;
  flex-direction: column;

  &__title {
    font-size: 9px;
    color: var(--text-secondary);
    font-family: 'JetBrains Mono', monospace;
    flex-shrink: 0;
    line-height: 1.2;
  }
  &__chart {
    flex: 1; min-height: 0; width: 100%;
  }
}

// ========================
// TOP Species Ranking — natural height, CSS grid layout
// ========================
.ranking-section {
  flex: 0 0 auto;
  background: rgba(0, 0, 0, 0.18);
  border: 1px solid rgba(0, 150, 255, 0.08);
  border-radius: 6px;
  padding: 8px 8px 6px;
}

.ranking-header {
  flex-shrink: 0;
  margin-bottom: 6px;
}

.ranking-title {
  display: flex; align-items: center; gap: 5px;
  font-size: 10px; color: var(--accent-cyan); font-weight: 500;
  font-family: 'JetBrains Mono', monospace;
}

.ranking-icon { color: var(--accent-cyan); }

.ranking-list {
  display: flex; flex-direction: column; gap: 5px;
}

.ranking-item {
  display: grid;
  grid-template-columns: 20px minmax(44px, auto) minmax(50px, 1fr) 34px 38px;
  align-items: center;
  gap: 5px;
  min-height: 40px;
  padding: 2px 4px;
  border-radius: 4px;
  transition: background 0.2s;

  &:hover {
    background: rgba(0, 150, 255, 0.04);
  }

  &__rank {
    width: 18px; height: 18px; border-radius: 4px;
    display: flex; align-items: center; justify-content: center;
    font-size: 9px; font-weight: 600;
    font-family: 'JetBrains Mono', monospace;
    color: var(--text-secondary);
    background: rgba(255, 255, 255, 0.04);
    &.top-3 {
      color: #fff;
      background: var(--rank-color);
      box-shadow: 0 0 6px color-mix(in srgb, var(--rank-color) 60%, transparent);
    }
  }

  &__name {
    font-size: 10px; color: var(--text-primary);
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    min-width: 0;
  }

  &__track {
    width: 100%; min-width: 0;
    height: 7px;
    background: rgba(255, 255, 255, 0.04);
    border-radius: 3px;
    overflow: hidden;
  }

  &__fill {
    height: 100%; border-radius: 3px;
    transition: width 0.8s cubic-bezier(0.4, 0, 0.2, 1);
    min-width: 2px;
  }

  &__count {
    text-align: right;
    font-family: 'JetBrains Mono', monospace;
    color: var(--text-secondary);
    font-size: 9px;
  }

  &__pct {
    text-align: right;
    font-family: 'JetBrains Mono', monospace;
    color: var(--accent-cyan);
    font-size: 9px;
    font-weight: 500;
  }
}
</style>
