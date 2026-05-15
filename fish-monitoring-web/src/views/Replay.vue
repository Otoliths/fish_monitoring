<template>
  <div class="replay-page">
    <div class="page-header">
      <h2 class="page-title">历史回溯</h2>
      <span class="record-summary">共 <strong>{{ totalRecords }}</strong> 条记录</span>
    </div>

    <!-- Filter Bar -->
    <div class="filter-bar panel-card">
      <div class="filter-row">
        <div class="filter-item">
          <label>开始时间</label>
          <el-date-picker v-model="startTime" type="datetime" size="small" style="width:170px"
            format="YYYY-MM-DD HH:mm" placeholder="开始" clearable />
        </div>
        <div class="filter-item">
          <label>结束时间</label>
          <el-date-picker v-model="endTime" type="datetime" size="small" style="width:170px"
            format="YYYY-MM-DD HH:mm" placeholder="结束" clearable />
        </div>
        <div class="filter-item">
          <label>监测站点</label>
          <el-select v-model="selectedSite" size="small" style="width:160px" clearable>
            <el-option label="全部站点" value="" />
            <el-option v-for="s in sites" :key="s" :label="s" :value="s" />
          </el-select>
        </div>
        <div class="filter-item">
          <label>物种筛选</label>
          <el-select v-model="selectedSpecies" size="small" style="width:140px" clearable>
            <el-option label="全部物种" value="" />
            <el-option v-for="s in allSpecies" :key="s" :label="s" :value="s" />
          </el-select>
        </div>
        <div class="filter-item">
          <el-button type="primary" size="small" @click="searchHistory">
            <el-icon><Search /></el-icon>
            查询
          </el-button>
          <el-button size="small" @click="resetFilters">重置</el-button>
        </div>
      </div>
    </div>

    <!-- Summary Stats -->
    <div class="summary-row">
      <div class="summary-card panel-card glow-border">
        <div class="summary-label">检测总数</div>
        <div class="stat-number">{{ displayCount }}</div>
      </div>
      <div class="summary-card panel-card glow-border">
        <div class="summary-label">物种种类</div>
        <div class="stat-number">{{ displayTypes }}</div>
      </div>
      <div class="summary-card panel-card glow-border">
        <div class="summary-label">平均置信度</div>
        <div class="stat-number">{{ displayAvgConf }}%</div>
      </div>
      <div class="summary-card panel-card glow-border">
        <div class="summary-label">平均体长</div>
        <div class="stat-number">{{ displayAvgLen }} cm</div>
      </div>
    </div>

    <!-- History Table -->
    <div class="table-wrap panel-card glow-border">
      <div class="table-header">
        <span class="panel-title">检测记录</span>
        <span class="record-count">{{ historyRecords.length }} 条记录</span>
      </div>
      <div class="scroll-wrap">
        <table>
          <thead>
            <tr>
              <th>缩略图</th>
              <th>时间</th>
              <th>物种</th>
              <th>置信度</th>
              <th>体长(cm)</th>
              <th>站点</th>
              <th>等级</th>
              <th>状态</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="d in paginatedRecords" :key="d.id" @click="showDetail(d)" class="clickable-row">
              <td>
                <img v-if="d.has_snapshot" :src="`/api/alarms/${d.id}/snapshot`" class="row-thumb" />
                <span v-else class="no-thumb">-</span>
              </td>
              <td class="time-cell">{{ d.alarm_time?.slice(11, 19) || d.alarm_time }}</td>
              <td>
                <span class="species-dot" :style="{ background: speciesColor(d.species) }"></span>
                {{ d.species }}
              </td>
              <td>{{ Math.round(d.confidence * 100) }}%</td>
              <td>{{ d.length_cm > 0 ? d.length_cm : '--' }}</td>
              <td>{{ d.camera_name }}</td>
              <td><span class="level-tag" :class="d.danger_level">{{ d.level_text }}</span></td>
              <td><span class="status-tag" :class="d.processed_status">{{ d.processed_status_text }}</span></td>
            </tr>
            <tr v-if="paginatedRecords.length === 0">
              <td colspan="8" class="empty-row">请选择条件后点击查询</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Pagination -->
    <div class="pagination-wrap" v-if="historyRecords.length > pageSize">
      <el-pagination v-model:current-page="currentPage" :page-size="pageSize" :total="historyRecords.length"
        layout="prev, pager, next" background small />
    </div>

    <!-- Detail Dialog -->
    <el-dialog v-model="detailVisible" title="检测详情" width="700px" destroy-on-close>
      <div v-if="detailRecord" class="detail-body">
        <div class="detail-image-area">
          <img v-if="detailRecord.has_snapshot && !detailShowOrig"
            :src="`/api/alarms/${detailRecord.id}/snapshot`" class="detail-img" />
          <img v-else-if="detailRecord.has_original && detailShowOrig"
            :src="`/api/alarms/${detailRecord.id}/original`" class="detail-img" />
          <div v-else class="no-image" style="height:260px"><span>暂无图片</span></div>
          <div class="image-toggle" v-if="detailRecord.has_snapshot && detailRecord.has_original">
            <button :class="{ active: !detailShowOrig }" @click="detailShowOrig = false">检测图</button>
            <button :class="{ active: detailShowOrig }" @click="detailShowOrig = true">原图</button>
          </div>
        </div>
        <div class="detail-info">
          <div class="info-grid">
            <div class="info-item"><label>时间</label><span>{{ detailRecord.alarm_time }}</span></div>
            <div class="info-item"><label>物种</label><span class="species-name">{{ detailRecord.species }}</span></div>
            <div class="info-item"><label>置信度</label><span>{{ Math.round(detailRecord.confidence * 100) }}%</span></div>
            <div class="info-item"><label>体长</label><span>{{ detailRecord.length_cm }} cm</span></div>
            <div class="info-item"><label>站点</label><span>{{ detailRecord.camera_name }}</span></div>
            <div class="info-item"><label>等级</label><span class="level-tag" :class="detailRecord.danger_level">{{ detailRecord.level_text }}</span></div>
            <div class="info-item"><label>状态</label><span class="status-tag" :class="detailRecord.processed_status">{{ detailRecord.processed_status_text }}</span></div>
            <div class="info-item"><label>数据源</label><span>{{ detailRecord.data_source }}</span></div>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { Search } from '@element-plus/icons-vue'
import { speciesColor, ALL_SPECIES as allSpeciesList } from '../utils/speciesColors'
import { useCountUp } from '../composables/useCountUp'

const startTime = ref<Date | null>(null)
const endTime = ref<Date | null>(null)
const selectedSite = ref('')
const selectedSpecies = ref('')
const currentPage = ref(1)
const pageSize = ref(15)
const totalRecords = ref(0)
const loading = ref(false)

const sites = ['鱼道摄像头 #1']
const allSpecies = allSpeciesList

interface HistoryRecord {
  id: number
  camera_name: string
  data_source: string
  species: string
  confidence: number
  length_cm: number
  danger_level: string
  level_text: string
  processed_status: string
  processed_status_text: string
  alarm_time: string
  has_snapshot: boolean
  has_original: boolean
}

const historyRecords = ref<HistoryRecord[]>([])

// Detail dialog
const detailVisible = ref(false)
const detailRecord = ref<HistoryRecord | null>(null)
const detailShowOrig = ref(false)

function showDetail(r: HistoryRecord) {
  detailRecord.value = r
  detailShowOrig.value = false
  detailVisible.value = true
}

const speciesTypes = computed(() => new Set(historyRecords.value.map(r => r.species)).size)

const avgConfidence = computed(() => {
  if (historyRecords.value.length === 0) return 0
  const sum = historyRecords.value.reduce((a, r) => a + r.confidence, 0)
  return Math.round((sum / historyRecords.value.length) * 100)
})

const avgLength = computed(() => {
  const valid = historyRecords.value.filter(r => r.length_cm > 0)
  if (valid.length === 0) return '--'
  return (valid.reduce((a, r) => a + r.length_cm, 0) / valid.length).toFixed(1)
})

const paginatedRecords = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return historyRecords.value.slice(start, start + pageSize.value)
})

function fmt(d: Date | null): string {
  if (!d) return ''
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

async function searchHistory() {
  loading.value = true
  try {
    const params = new URLSearchParams({ limit: '500' })
    if (selectedSpecies.value) params.set('species', selectedSpecies.value)
    if (selectedSite.value) params.set('camera_name', selectedSite.value)
    if (startTime.value) params.set('start_time', fmt(startTime.value))
    if (endTime.value) params.set('end_time', fmt(endTime.value))
    const res = await fetch(`/api/alarms?${params}`)
    if (res.ok) {
      const data = await res.json()
      totalRecords.value = data.total || 0
      historyRecords.value = data.items || []
    }
  } catch { historyRecords.value = [] }
  finally {
    loading.value = false
    currentPage.value = 1
  }
}

function resetFilters() {
  startTime.value = null
  endTime.value = null
  selectedSite.value = ''
  selectedSpecies.value = ''
  searchHistory()
}

// CountUp animations for stat cards
const { displayValue: displayCount, setValue: setCount } = useCountUp(300)
const { displayValue: displayTypes, setValue: setTypes } = useCountUp(300)
const { displayValue: displayAvgConf, setValue: setAvgConf } = useCountUp(300)
const { displayValue: displayAvgLen, setValue: setAvgLen } = useCountUp(300)

watch(() => historyRecords.value.length, (v) => setCount(v))
watch(speciesTypes, (v) => setTypes(v))
watch(avgConfidence, (v) => setAvgConf(v))
watch(() => {
  const valid = historyRecords.value.filter(r => r.length_cm > 0)
  return valid.length > 0 ? parseFloat((valid.reduce((a, r) => a + r.length_cm, 0) / valid.length).toFixed(1)) : 0
}, (v) => setAvgLen(v))
</script>

<style lang="scss" scoped>
.replay-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 0;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-shrink: 0;
}

.page-title {
  font-size: 18px;
  color: var(--text-primary);
  margin: 0;
}

.record-summary {
  font-size: 13px;
  color: var(--text-secondary);
  strong { color: var(--text-primary); }
}

.filter-bar {
  padding: 12px 14px;
  flex-shrink: 0;
}

.filter-row {
  display: flex;
  gap: 14px;
  align-items: flex-end;
  flex-wrap: wrap;
}

.filter-item {
  display: flex;
  flex-direction: column;
  gap: 3px;
  label { font-size: 11px; color: var(--text-secondary); }
}

.summary-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
  flex-shrink: 0;
}

.summary-card {
  text-align: center;
  padding: 14px;
}

.summary-label {
  font-size: 12px;
  color: var(--text-secondary);
  margin-bottom: 4px;
}

.stat-number {
  font-size: 26px;
  font-weight: 700;
  color: var(--accent-cyan);
}

.table-wrap {
  padding: 12px;
  flex: 1;
  min-height: 0;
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

.scroll-wrap {
  flex: 1;
  min-height: 0;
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
  z-index: 1;
}

tbody td {
  padding: 7px 6px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
}

.clickable-row {
  cursor: pointer;
  transition: background 0.15s;
  &:hover { background: rgba(0, 150, 255, 0.08); }
}

.row-thumb {
  width: 56px;
  height: 36px;
  object-fit: cover;
  border-radius: 3px;
}

.no-thumb {
  color: var(--text-secondary);
  font-size: 11px;
}

.species-dot {
  display: inline-block;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  margin-right: 5px;
}

.time-cell {
  color: var(--text-secondary);
  font-size: 12px;
  white-space: nowrap;
}

.level-tag {
  font-size: 11px;
  padding: 1px 6px;
  border-radius: 3px;
  &.critical { background: rgba(255, 68, 85, 0.25); color: #ff4455; }
  &.warning { background: rgba(255, 170, 0, 0.25); color: #ffaa00; }
  &.info { background: rgba(24, 144, 255, 0.25); color: #1890ff; }
}

.status-tag {
  font-size: 11px;
  padding: 1px 6px;
  border-radius: 3px;
  &.unprocessed { background: rgba(255, 170, 0, 0.25); color: #ffaa00; }
  &.confirmed { background: rgba(0, 255, 136, 0.25); color: #00ff88; }
  &.false_positive { background: rgba(255, 68, 85, 0.25); color: #ff4455; }
}

.empty-row {
  text-align: center;
  color: var(--text-secondary);
  padding: 30px;
}

.pagination-wrap {
  display: flex;
  justify-content: center;
  flex-shrink: 0;
}

/* Detail dialog */
.detail-body {
  display: flex;
  gap: 16px;
}

.detail-image-area {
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

.detail-img {
  width: 100%;
  max-height: 320px;
  object-fit: contain;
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
    &.active { background: rgba(0, 150, 255, 0.35); border-color: var(--accent-cyan); color: #fff; }
  }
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

.detail-info {
  flex: 1;
  min-width: 240px;
}

.info-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px 16px;
  font-size: 13px;
  .info-item {
    display: flex;
    flex-direction: column;
    gap: 2px;
    label { font-size: 11px; color: var(--text-secondary); }
    span { color: var(--text-primary); }
  }
}

.species-name {
  font-weight: 600;
  font-size: 15px !important;
  color: var(--accent-cyan) !important;
}
</style>
