<template>
  <div class="dashboard">
    <!-- Top Bar -->
    <div class="top-bar">
      <div class="top-left">
        <button class="admin-toggle" @click="app.toggleSidebar()" :title="app.sidebarHidden ? '显示导航栏' : '隐藏导航栏'">
          <el-icon :size="18"><Expand v-if="app.sidebarHidden" /><Fold v-else /></el-icon>
          <span>{{ app.sidebarHidden ? '显示导航' : '隐藏导航' }}</span>
        </button>
      </div>
      <div class="top-center">
        <span v-if="!editingTitle" class="dashboard-title" @dblclick="startEditTitle">
          {{ dashboardTitle }}
          <el-icon :size="14" class="edit-title-icon" @click.stop="startEditTitle"><EditPen /></el-icon>
        </span>
        <el-input
          v-else
          v-model="dashboardTitle"
          size="small"
          class="title-input"
          @blur="endEditTitle"
          @keyup.enter="endEditTitle"
          ref="titleInputRef"
        />
      </div>
      <div class="top-right">
        <span class="current-datetime">{{ formattedDateTime }}</span>
        <span class="live-badge">
          <span class="live-dot"></span> LIVE
        </span>
        <el-tooltip placement="bottom" :show-after="300">
          <template #content>
            <div style="font-size:12px; line-height:1.6">
              <div>总容量: {{ storageInfo.total_gb }} GB</div>
              <div>已用: {{ storageInfo.used_gb }} GB ({{ storageInfo.used_pct }}%)</div>
              <div>数据库: {{ storageInfo.db_size_mb }} MB</div>
              <div v-if="storageInfo.used_pct > storageInfo.warn_pct" style="color:#ff4444;margin-top:4px">存储空间不足，请及时清理</div>
            </div>
          </template>
          <span class="storage-badge" :class="{ warning: storageInfo.used_pct > storageInfo.warn_pct, critical: storageInfo.used_pct > storageInfo.prune_pct }" title="存储状态">
            <el-icon :size="14"><FolderOpened /></el-icon>
            {{ storageInfo.used_pct }}%
          </span>
        </el-tooltip>
        <el-button
          size="small"
          @click="showCleanupDialog = true"
          style="font-size:11px; padding:2px 8px;"
        >
          <el-icon :size="13"><Delete /></el-icon>
        </el-button>
      </div>
    </div>

    <!-- Main Content Area -->
    <div class="main-area">
      <!-- Left Panel: Statistics -->
      <div class="left-panel">
        <StatsPanel
          :species-types-option="speciesTypesOption"
          :total-count-option="totalCountOption"
          :ratio-bar-option="ratioBarOption"
          :target-chart-option="targetChartOption"
          :target-species="targetSpecies"
          :all-species="allSpecies"
          :time-options="timeOptions"
          :time-range="timeRange"
          :species-list="store.speciesList"
          :online-camera-count="onlineCameraCount"
          :total-camera-count="totalCameraCount"
          :ai-status="aiStatus"
          :fps="fps"
          @update:time-range="timeRange = $event"
          @update:target-species="targetSpecies = $event"
        />
      </div>

      <!-- Center: Video + Detection Table -->
      <div class="center-panel">
        <VideoPlayer />
        <RealtimeRecordTable :detections="store.detectionHistory" />
      </div>

      <!-- Right Panel: Events -->
      <div class="right-panel">
        <HistorySnapshotPanel :alarms="recentAlarms" @show-alarm-detail="showAlarmDetail" />
        <EventTimeline :events="recentEvents" :flash-keys="eventFlashKeys" />
      </div>
    </div>

    <!-- Alarm Snapshot Detail Dialog -->
    <el-dialog
      v-model="alarmDetailVisible"
      title="告警详情"
      width="700px"
      class="dark-dialog"
      destroy-on-close
    >
      <div v-if="alarmDetail" class="alarm-detail-body">
        <div class="alarm-detail-img-area">
          <img
            v-if="alarmDetail.has_snapshot && !alarmDetailShowOrig"
            :src="`/api/alarms/${alarmDetail.id}/snapshot`"
            class="alarm-detail-img"
          />
          <img
            v-else-if="alarmDetail.has_original && alarmDetailShowOrig"
            :src="`/api/alarms/${alarmDetail.id}/original`"
            class="alarm-detail-img"
          />
          <div v-else class="no-image" style="height:280px"><span>暂无图片</span></div>
          <div class="image-toggle" v-if="alarmDetail.has_snapshot && alarmDetail.has_original">
            <button :class="{ active: !alarmDetailShowOrig }" @click="alarmDetailShowOrig = false">检测图</button>
            <button :class="{ active: alarmDetailShowOrig }" @click="alarmDetailShowOrig = true">原图</button>
          </div>
        </div>
        <div class="alarm-detail-info">
          <div class="info-grid">
            <div class="info-item"><label>检测时间</label><span>{{ alarmDetail.alarm_time }}</span></div>
            <div class="info-item"><label>鱼类</label><span class="species-name">{{ alarmDetail.species }}</span></div>
            <div class="info-item"><label>置信度</label><span>{{ Math.round(alarmDetail.confidence * 100) }}%</span></div>
            <div class="info-item"><label>体长</label><span>{{ alarmDetail.length_cm }} cm</span></div>
            <div class="info-item"><label>尾数</label><span>{{ alarmDetail.count }}</span></div>
            <div class="info-item"><label>等级</label><span class="level-tag" :class="alarmDetail.level || 'info'">{{ alarmDetail.level_text || alarmDetail.level }}</span></div>
            <div class="info-item"><label>站点</label><span>{{ alarmDetail.camera_name }}</span></div>
            <div class="info-item"><label>数据源</label><span>{{ alarmDetail.data_source }}</span></div>
            <div class="info-item"><label>状态</label><span class="status-tag" :class="alarmDetail.processed_status">{{ alarmDetail.processed_status_text }}</span></div>
          </div>
        </div>
      </div>
    </el-dialog>

    <!-- Data Cleanup Dialog -->
    <el-dialog
      v-model="showCleanupDialog"
      title="数据清理"
      width="460px"
      class="dark-dialog"
      destroy-on-close
    >
      <div class="cleanup-body">
        <div class="cleanup-stats">
          <span>数据库: <strong>{{ storageInfo.db_size_mb }} MB</strong></span>
          <span>总记录: <strong>{{ storageInfo.used_pct > 0 ? '约 ' + Math.round(storageInfo.db_size_mb / 0.025) : '--' }} 条</strong></span>
        </div>
        <el-divider style="margin:12px 0; border-color:rgba(255,255,255,0.06)" />
        <div class="cleanup-options">
          <div class="cleanup-option">
            <el-radio-group v-model="cleanupMode" size="small">
              <el-radio value="count" style="margin-bottom:10px; display:block; color:var(--text-primary)">
                保留最新记录条数
              </el-radio>
              <el-radio value="days" style="color:var(--text-primary)">
                保留最近天数
              </el-radio>
            </el-radio-group>
          </div>
          <div class="cleanup-input" v-if="cleanupMode === 'count'">
            <span>保留最新</span>
            <el-input-number v-model="cleanupKeepCount" :min="100" :max="100000" :step="1000" size="small" style="width:140px" />
            <span>条记录</span>
          </div>
          <div class="cleanup-input" v-else>
            <span>保留最近</span>
            <el-input-number v-model="cleanupKeepDays" :min="1" :max="365" :step="1" size="small" style="width:100px" />
            <span>天</span>
          </div>
        </div>
        <div v-if="cleaningUp" class="cleanup-progress">
          <el-progress :percentage="cleanupProgress" :stroke-width="8"
            :color="cleanupError ? '#ff4444' : '#00ff88'" />
          <p class="cleanup-phase">{{ cleanupPhaseText }}</p>
        </div>
        <p v-else class="cleanup-hint">
          <el-icon :size="14"><WarningFilled /></el-icon>
          清理将优先删除已处理的记录，未处理告警将最后删除。此操作不可恢复。
        </p>
      </div>
      <template #footer>
        <el-button @click="showCleanupDialog = false" :disabled="cleaningUp">取消</el-button>
        <el-button type="danger" @click="doCleanup" :loading="cleaningUp" :disabled="cleaningUp">
          {{ cleaningUp ? '清理中...' : '确认清理' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { Expand, Fold, EditPen, Picture, Bell, FolderOpened, Delete, WarningFilled } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { useDetectionStore } from '../stores/detection'
import { useAppStore } from '../stores/app'
import { useDataSourceStore } from '../stores/dataSource'
import { speciesColor, ALL_SPECIES as allSpeciesList } from '../utils/speciesColors'
import VideoPlayer from '../components/VideoPlayer.vue'
import StatsPanel from '../components/StatsPanel.vue'
import RealtimeRecordTable from '../components/RealtimeRecordTable.vue'
import HistorySnapshotPanel from '../components/HistorySnapshotPanel.vue'
import EventTimeline from '../components/EventTimeline.vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { PieChart, LineChart, BarChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent, TitleComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

use([PieChart, LineChart, BarChart, GridComponent, TooltipComponent, LegendComponent, TitleComponent, CanvasRenderer])

// Dashboard title
const DASHBOARD_TITLE_KEY = 'fish_dashboard_title'
const dashboardTitle = ref(localStorage.getItem(DASHBOARD_TITLE_KEY) || '鱼类智能监测')
const editingTitle = ref(false)
const titleInputRef = ref<any>(null)

function startEditTitle() {
  editingTitle.value = true
  setTimeout(() => titleInputRef.value?.focus?.(), 50)
}
function endEditTitle() {
  editingTitle.value = false
  localStorage.setItem(DASHBOARD_TITLE_KEY, dashboardTitle.value)
}

const store = useDetectionStore()
const app = useAppStore()
const dsStore = useDataSourceStore()

// StatsPanel KPIs
const onlineCameraCount = computed(() => dsStore.activeSources.filter(s => s.onlineStatus === 'online' || s.status === 'running').length)
const totalCameraCount = computed(() => dsStore.dataSources.filter(s => s.type === 'camera' || s.type === 'stream' || s.type === 'video').length)
const aiStatus = computed(() => {
  if (!store.connected) return 'offline'
  if (store.detections.length > 0) return 'detecting'
  return 'idle'
})
const fps = computed(() => store.currentFps)

// Time dimension
const timeOptions = [
  { label: '实时', value: 'realtime' },
  { label: '本周', value: 'week' },
  { label: '本月', value: 'month' },
  { label: '本年', value: 'year' },
]
const timeRange = ref('realtime')

const weekDays = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六']
const formattedDateTime = computed(() => {
  const ts = store.currentTimestamp
  if (!ts) {
    const now = new Date()
    return `${now.getFullYear()}年${pad(now.getMonth() + 1)}月${pad(now.getDate())}日 ${pad(now.getHours())}:${pad(now.getMinutes())} ${weekDays[now.getDay()]}`
  }
  try {
    const d = new Date(ts)
    return `${d.getFullYear()}年${pad(d.getMonth() + 1)}月${pad(d.getDate())}日 ${pad(d.getHours())}:${pad(d.getMinutes())} ${weekDays[d.getDay()]}`
  } catch {
    return ts
  }
})
function pad(n: number) { return n < 10 ? '0' + n : '' + n }

// ---- Time-bucketed aggregation ----

interface Bucket {
  label: string
  count: number
  species: Map<string, number>
}

function getTimeBuckets(): Bucket[] {
  const history = store.detectionHistory
  const now = new Date()
  const buckets: Bucket[] = []

  if (timeRange.value === 'realtime') {
    for (let i = 5; i >= 0; i--) {
      const h = new Date(now.getTime() - i * 60 * 60 * 1000)
      buckets.push({ label: `${h.getHours()}时`, count: 0, species: new Map() })
    }
    for (const d of history) {
      try {
        const t = new Date(d.timestamp || '')
        if (isNaN(t.getTime())) continue
        const diffH = (now.getTime() - t.getTime()) / (60 * 60 * 1000)
        if (diffH < 0 || diffH >= 6) continue
        const idx = buckets.length - 1 - Math.floor(diffH)
        if (idx >= 0 && idx < buckets.length) {
          buckets[idx].count++
          const sp = buckets[idx].species
          sp.set(d.species, (sp.get(d.species) || 0) + 1)
        }
      } catch {}
    }
  } else if (timeRange.value === 'week') {
    for (let i = 6; i >= 0; i--) {
      const d = new Date(now.getTime() - i * 24 * 60 * 60 * 1000)
      buckets.push({ label: `${d.getMonth() + 1}/${d.getDate()}`, count: 0, species: new Map() })
    }
    for (const d of history) {
      try {
        const t = new Date(d.timestamp || '')
        if (isNaN(t.getTime())) continue
        const diffD = (now.getTime() - t.getTime()) / (24 * 60 * 60 * 1000)
        if (diffD < 0 || diffD >= 7) continue
        const idx = buckets.length - 1 - Math.floor(diffD)
        if (idx >= 0 && idx < buckets.length) {
          buckets[idx].count++
          const sp = buckets[idx].species
          sp.set(d.species, (sp.get(d.species) || 0) + 1)
        }
      } catch {}
    }
  } else if (timeRange.value === 'month') {
    for (let i = 29; i >= 0; i--) {
      const d = new Date(now.getTime() - i * 24 * 60 * 60 * 1000)
      buckets.push({ label: `${d.getMonth() + 1}/${d.getDate()}`, count: 0, species: new Map() })
    }
    for (const d of history) {
      try {
        const t = new Date(d.timestamp || '')
        if (isNaN(t.getTime())) continue
        const diffD = (now.getTime() - t.getTime()) / (24 * 60 * 60 * 1000)
        if (diffD < 0 || diffD >= 30) continue
        const idx = buckets.length - 1 - Math.floor(diffD)
        if (idx >= 0 && idx < buckets.length) {
          buckets[idx].count++
          const sp = buckets[idx].species
          sp.set(d.species, (sp.get(d.species) || 0) + 1)
        }
      } catch {}
    }
  } else { // year
    for (let i = 11; i >= 0; i--) {
      const m = new Date(now.getFullYear(), now.getMonth() - i, 1)
      buckets.push({ label: `${m.getFullYear()}/${m.getMonth() + 1}`, count: 0, species: new Map() })
    }
    for (const d of history) {
      try {
        const t = new Date(d.timestamp || '')
        if (isNaN(t.getTime())) continue
        const diffMonths = (now.getFullYear() - t.getFullYear()) * 12 + (now.getMonth() - t.getMonth())
        if (diffMonths < 0 || diffMonths >= 12) continue
        const idx = buckets.length - 1 - diffMonths
        if (idx >= 0 && idx < buckets.length) {
          buckets[idx].count++
          const sp = buckets[idx].species
          sp.set(d.species, (sp.get(d.species) || 0) + 1)
        }
      } catch {}
    }
  }
  return buckets
}

// Chart config helper
function chartGrid() {
  return { top: 8, right: 8, bottom: 20, left: 32 }
}
function xAxis(data: string[]) {
  return { type: 'category' as const, data, axisLabel: { color: '#8899bb', fontSize: 9, rotate: timeRange.value === 'month' ? 45 : 0 } }
}
function yAxis() {
  return { type: 'value' as const, minInterval: 1, axisLabel: { color: '#8899bb', fontSize: 9 }, splitLine: { lineStyle: { color: 'rgba(255,255,255,0.06)' } } }
}

// Module 1: Species Types line chart — Y = unique species count, X = time buckets
const speciesTypesOption = computed(() => {
  const buckets = getTimeBuckets()
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis' },
    grid: chartGrid(),
    xAxis: xAxis(buckets.map(b => b.label)),
    yAxis: { ...yAxis(), name: '种', nameTextStyle: { color: '#8899bb', fontSize: 9 } },
    series: [{
      type: 'line', smooth: true,
      data: buckets.map(b => b.species.size),
      lineStyle: { color: '#00d4ff', width: 2 },
      itemStyle: { color: '#00d4ff' },
      symbol: 'circle', symbolSize: 4,
      areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: 'rgba(0,212,255,0.2)' }, { offset: 1, color: 'rgba(0,212,255,0)' }] } },
    }],
  }
})

// Module 2: Individual Count line chart — Y = individual count, X = time buckets
const totalCountOption = computed(() => {
  const buckets = getTimeBuckets()
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis' },
    grid: chartGrid(),
    xAxis: xAxis(buckets.map(b => b.label)),
    yAxis: { ...yAxis(), name: '尾', nameTextStyle: { color: '#8899bb', fontSize: 9 } },
    series: [{
      type: 'line', smooth: true,
      data: buckets.map(b => b.count),
      lineStyle: { color: '#44ff88', width: 2 },
      itemStyle: { color: '#44ff88' },
      symbol: 'circle', symbolSize: 4,
      areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: 'rgba(68,255,136,0.2)' }, { offset: 1, color: 'rgba(68,255,136,0)' }] } },
    }],
  }
})

// Module 3: Species Ratio — horizontal bar chart, Y = species name + count, no X axis
const ratioBarOption = computed(() => {
  const speciesData = store.speciesList.slice(0, 8)
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' }, formatter: '{b}: {c} 尾' },
    grid: { top: 8, right: 20, bottom: 8, left: 8 },
    xAxis: { type: 'value', show: false, minInterval: 1 },
    yAxis: {
      type: 'category',
      data: speciesData.map(s => `${s.species}  ${s.count}尾`).reverse(),
      axisLabel: { color: '#8899bb', fontSize: 9 },
      axisLine: { show: false },
      axisTick: { show: false },
      inverse: true,
    },
    series: [{
      type: 'bar',
      data: speciesData.map(s => ({ value: s.count, itemStyle: { color: speciesColor(s.species), borderRadius: [0, 4, 4, 0] } })).reverse(),
      barWidth: 12,
      label: { show: false },
    }],
  }
})

// Module 4: Target Species — line chart with time-based X axis
const allSpecies = ref(allSpeciesList)
const targetSpecies = ref<string[]>([])
const targetChartOption = computed(() => {
  const buckets = getTimeBuckets()
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis' },
    grid: chartGrid(),
    xAxis: xAxis(buckets.map(b => b.label)),
    yAxis: yAxis(),
    series: targetSpecies.value.map(name => ({
      name,
      type: 'line',
      smooth: true,
      data: buckets.map(b => b.species.get(name) || 0),
      lineStyle: { color: speciesColor(name), width: 2 },
      itemStyle: { color: speciesColor(name) },
      symbol: 'none',
    })),
  }
})

const recentSnapshots = computed(() =>
  store.detectionHistory.slice(-4).reverse()
)

const recentAlarms = ref<any[]>([])

async function fetchRecentAlarms() {
  try {
    const res = await fetch('/api/alarms?limit=4')
    if (res.ok) {
      const data = await res.json()
      recentAlarms.value = data.items || []
    }
  } catch {}
}

const recentEvents = computed(() =>
  store.detectionHistory.slice(-8).reverse().map(d => ({
    species: d.species,
    timestamp: d.timestamp || store.currentTimestamp,
    key: `${d.track_id || 0}-${d.timestamp || ''}`,
  }))
)

// Event flash tracking
const eventFlashKeys = ref(new Set<string>())
let prevEventLen = 0
watch(() => store.detectionHistory.length, (len) => {
  if (len > prevEventLen) {
    const newItems = store.detectionHistory.slice(prevEventLen)
    newItems.forEach(d => {
      const key = `${(d as any).track_id || 0}-${d.timestamp || ''}`
      eventFlashKeys.value = new Set([...eventFlashKeys.value, key])
      setTimeout(() => {
        eventFlashKeys.value = new Set([...eventFlashKeys.value].filter(k => k !== key))
      }, 600)
    })
  }
  prevEventLen = len
})

// Alarm detail dialog
const alarmDetailVisible = ref(false)
const alarmDetail = ref<any>(null)
const alarmDetailShowOrig = ref(false)

function showAlarmDetail(alarm: any) {
  alarmDetail.value = alarm
  alarmDetailShowOrig.value = false
  alarmDetailVisible.value = true
}

// Storage monitoring
const storageInfo = ref({
  total_gb: 0, used_gb: 0, free_gb: 0, used_pct: 0,
  db_size_mb: 0, warn_pct: 80, prune_pct: 90,
})
const cleaningUp = ref(false)
const cleanupProgress = ref(0)
const cleanupError = ref(false)
const cleanupPhaseText = ref('')
const showCleanupDialog = ref(false)
const cleanupMode = ref<'count' | 'days'>('count')
const cleanupKeepCount = ref(5000)
const cleanupKeepDays = ref(7)

async function fetchStorageInfo() {
  try {
    const res = await fetch('/api/system/storage')
    if (res.ok) storageInfo.value = await res.json()
  } catch {}
}

async function doCleanup() {
  cleaningUp.value = true
  cleanupProgress.value = 0
  cleanupError.value = false
  cleanupPhaseText.value = '正在启动...'

  try {
    const params = new URLSearchParams()
    if (cleanupMode.value === 'days') {
      params.set('keep_days', String(cleanupKeepDays.value))
    } else {
      params.set('keep_count', String(cleanupKeepCount.value))
    }

    // Start cleanup (returns immediately)
    const res = await fetch(`/api/system/cleanup?${params}`, { method: 'POST' })
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: '请求失败' }))
      ElMessage.error(err.detail || '清理启动失败')
      cleaningUp.value = false
      return
    }

    // Poll for status every 1.5 seconds
    const phaseLabels: Record<string, string> = {
      starting: '正在启动...',
      counting: '正在统计记录...',
      deleting_by_age: '按时间清理中...',
      deleting_by_count: '按数量清理中...',
      checkpoint: '正在整理数据库...',
      vacuum: '正在压缩数据库文件...',
      done: '清理完成',
      error: '清理失败',
    }

    let pollTimer: ReturnType<typeof setInterval> | null = null
    await new Promise<void>((resolve) => {
      pollTimer = setInterval(async () => {
        try {
          const sr = await fetch('/api/system/cleanup/status')
          if (!sr.ok) return
          const status = await sr.json()
          cleanupProgress.value = status.progress || 0
          cleanupPhaseText.value = phaseLabels[status.phase] || status.phase || ''
          if (!status.running) {
            cleanupError.value = !!status.error
            if (status.error) {
              ElMessage.error(`清理失败: ${status.error}`)
            } else if (status.deleted > 0) {
              ElMessage.success(`已清理 ${status.deleted} 条记录`)
            } else {
              ElMessage.info('没有需要清理的数据')
            }
            resolve()
          }
        } catch {
          // Network error during polling — keep trying
        }
      }, 1500)
    })

    if (pollTimer) clearInterval(pollTimer)
    showCleanupDialog.value = false
    fetchStorageInfo()
  } catch {
    ElMessage.error('清理请求失败')
  } finally {
    cleaningUp.value = false
    cleanupProgress.value = 0
  }
}

// Periodically refresh alarms
let alarmTimer: ReturnType<typeof setInterval> | null = null

let storageTimer: ReturnType<typeof setInterval> | null = null

onMounted(() => {
  dsStore.fetchAll()
  fetchRecentAlarms()
  fetchStorageInfo()
  alarmTimer = setInterval(fetchRecentAlarms, 5000)
  storageTimer = setInterval(fetchStorageInfo, 30000)
})

onUnmounted(() => {
  if (alarmTimer) clearInterval(alarmTimer)
  if (storageTimer) clearInterval(storageTimer)
})

function formatTime(ts?: string): string {
  if (!ts) return '--:--:--'
  try { return new Date(ts).toLocaleTimeString() }
  catch { return ts.slice(11, 19) || ts }
}
</script>

<style lang="scss">
// Shared HUD panel styles + Dashboard layout
@import '../styles/tech-panel.scss';
@import '../styles/dashboard.scss';
</style>

<style lang="scss" scoped>
.dashboard {
  display: flex;
  flex-direction: column;
  height: 100%;
  gap: 10px;
  min-height: 0;
}

/* ---- Top Bar ---- */
.top-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 4px;
  flex-shrink: 0;
  position: relative;
}

.top-center {
  position: absolute;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  align-items: center;
}

.dashboard-title {
  font-size: 20px;
  font-weight: 700;
  color: var(--accent-cyan);
  letter-spacing: 4px;
  text-shadow: 0 0 20px rgba(0, 212, 255, 0.4), 0 0 40px rgba(0, 212, 255, 0.15);
  white-space: nowrap;
  cursor: pointer;
  user-select: none;

  .edit-title-icon {
    margin-left: 6px;
    opacity: 0;
    transition: opacity 0.2s;
    color: var(--text-secondary);
    vertical-align: middle;
  }

  &:hover .edit-title-icon {
    opacity: 1;
  }
}

.title-input {
  width: 240px;
}

.top-left {
  display: flex;
  align-items: center;
  gap: 12px;
  z-index: 1;
}

.admin-toggle {
  display: flex;
  align-items: center;
  gap: 6px;
  background: var(--bg-card);
  border: 1px solid var(--border-accent);
  border-radius: 6px;
  color: var(--text-primary);
  padding: 6px 14px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.2s;
  white-space: nowrap;

  &:hover {
    background: rgba(0, 150, 255, 0.15);
    border-color: var(--accent-cyan);
    color: var(--accent-cyan);
  }
}

.top-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.current-datetime {
  font-size: 14px;
  color: var(--text-primary);
  font-weight: 500;
  white-space: nowrap;
  letter-spacing: 0.5px;
}

.live-badge {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--accent-red);
  font-weight: bold;
  letter-spacing: 2px;
  animation: livePulse 1.5s infinite;
}

.live-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--accent-red);
  box-shadow: 0 0 8px var(--accent-red);
}

@keyframes livePulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.6; transform: scale(1.08); }
}

.storage-badge {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--text-secondary);
  background: rgba(0, 255, 136, 0.12);
  padding: 3px 8px;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.3s;

  &.warning {
    color: #ffaa00;
    background: rgba(255, 170, 0, 0.15);
  }

  &.critical {
    color: #ff4444;
    background: rgba(255, 68, 68, 0.2);
    animation: storagePulse 2s infinite;
  }
}

@keyframes storagePulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.6; }
}
/* ---- Alarm Detail Dialog ---- */
.alarm-detail-body {
  display: flex;
  gap: 20px;
  max-height: 460px;
}

.alarm-detail-img-area {
  flex: 1;
  min-width: 0;
  position: relative;
  background: #000;
  border-radius: 6px;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
}

.alarm-detail-img {
  width: 100%;
  max-height: 360px;
  object-fit: contain;
}

.alarm-detail-info {
  flex: 1;
  min-width: 240px;
}

.alarm-detail-info .info-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px 16px;
  font-size: 13px;
}

.alarm-detail-info .info-item {
  display: flex;
  flex-direction: column;
  gap: 2px;

  label {
    font-size: 11px;
    color: var(--text-secondary);
  }

  span {
    color: var(--text-primary);
  }
}

.alarm-detail-info .species-name {
  font-weight: 600;
  font-size: 15px;
  color: var(--accent-cyan);
}

.image-toggle {
  position: absolute;
  top: 6px;
  right: 6px;
  display: flex;
  gap: 3px;

  button {
    background: rgba(0, 0, 0, 0.55);
    border: 1px solid rgba(255, 255, 255, 0.15);
    color: rgba(255, 255, 255, 0.6);
    padding: 3px 9px;
    border-radius: 3px;
    font-size: 11px;
    cursor: pointer;

    &.active {
      background: rgba(0, 150, 255, 0.35);
      border-color: var(--accent-cyan);
      color: #fff;
    }
  }
}

.level-tag {
  font-size: 11px;
  padding: 1px 6px;
  border-radius: 3px;

  &.critical { background: rgba(255, 68, 85, 0.25); color: #ff4455; }
  &.warning  { background: rgba(255, 170, 0, 0.25); color: #ffaa00; }
  &.info     { background: rgba(24, 144, 255, 0.25); color: #1890ff; }
}

.status-tag {
  font-size: 11px;
  padding: 1px 6px;
  border-radius: 3px;

  &.unprocessed    { background: rgba(255, 170, 0, 0.25); color: #ffaa00; }
  &.confirmed      { background: rgba(0, 255, 136, 0.25); color: #00ff88; }
  &.false_positive { background: rgba(255, 68, 85, 0.25); color: #ff4455; }
}

.no-image {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: rgba(255, 255, 255, 0.25);
  font-size: 12px;
  background: rgba(0, 0, 0, 0.3);
}

/* ---- Cleanup Dialog ---- */
.cleanup-body {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.cleanup-stats {
  display: flex;
  gap: 24px;
  font-size: 13px;
  color: var(--text-secondary);

  strong {
    color: var(--text-primary);
    font-size: 16px;
  }
}

.cleanup-options {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.cleanup-input {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 13px;
  color: var(--text-secondary);
  padding-left: 24px;
}

.cleanup-hint {
  font-size: 12px;
  color: rgba(255, 170, 0, 0.7);
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 4px 0 0;
}
</style>
