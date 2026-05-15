<template>
  <div class="alarms-page">
    <!-- Compact Top Bar -->
    <div class="top-bar panel-card">
      <div class="top-row">
        <h2 class="page-title">告警记录</h2>
        <span class="alarm-summary">
          共 <strong>{{ displayTotal }}</strong> 条，未处理 <strong class="unprocessed">{{ displayUnprocessed }}</strong> 条
        </span>
        <div class="top-actions">
          <el-button size="small" @click="exportCSV" :disabled="alarms.length === 0">
            <el-icon :size="14"><Download /></el-icon> CSV
          </el-button>
          <el-button size="small" @click="exportJSON" :disabled="alarms.length === 0">
            <el-icon :size="14"><Document /></el-icon> JSON
          </el-button>
        </div>
      </div>

      <!-- Single-row filter bar -->
      <div class="filter-row">
        <el-select v-model="filters.data_source" size="small" style="width:80px" clearable placeholder="数据源">
          <el-option label="全部" value="" />
          <el-option label="RTSP" value="rtsp" />
          <el-option label="HLS" value="hls" />
          <el-option label="本地" value="local" />
        </el-select>
        <el-select v-model="filters.detection_type" size="small" style="width:90px" clearable placeholder="检测类型">
          <el-option label="全部" value="" />
          <el-option label="普通检测" value="detection" />
          <el-option label="告警" value="alarm" />
        </el-select>
        <el-select v-model="filters.danger_level" size="small" style="width:80px" clearable placeholder="危险等级">
          <el-option label="全部" value="" />
          <el-option label="严重" value="critical" />
          <el-option label="警告" value="warning" />
          <el-option label="提示" value="info" />
        </el-select>
        <el-select v-model="filters.processed_status" size="small" style="width:90px" clearable placeholder="处理状态">
          <el-option label="全部" value="" />
          <el-option label="未处理" value="unprocessed" />
          <el-option label="已确认" value="confirmed" />
          <el-option label="误报" value="false_positive" />
        </el-select>
        <el-select v-model="filters.species" size="small" style="width:90px" clearable placeholder="物种">
          <el-option label="全部" value="" />
          <el-option v-for="s in allSpecies" :key="s" :label="s" :value="s" />
        </el-select>
        <el-date-picker v-model="filters.start_time" type="datetime" size="small" style="width:155px"
          format="YYYY-MM-DD HH:mm" placeholder="开始时间" clearable />
        <el-date-picker v-model="filters.end_time" type="datetime" size="small" style="width:155px"
          format="YYYY-MM-DD HH:mm" placeholder="结束时间" clearable />
        <el-input v-model="filters.search" size="small" placeholder="搜索物种/摄像头..." style="width:150px" clearable
          @keyup.enter="doSearch" />
        <el-button type="primary" size="small" @click="doSearch">搜索</el-button>
        <el-button size="small" @click="resetFilters">重置</el-button>
      </div>
    </div>

    <!-- Action Bar -->
    <div class="action-bar">
      <div class="action-left">
        <el-button-group size="small">
          <el-button :type="viewMode === 'card' ? 'primary' : 'default'" @click="viewMode = 'card'">
            <el-icon :size="14"><Grid /></el-icon>
          </el-button>
          <el-button :type="viewMode === 'table' ? 'primary' : 'default'" @click="viewMode = 'table'">
            <el-icon :size="14"><List /></el-icon>
          </el-button>
        </el-button-group>
        <el-button size="small" @click="selectAll" v-if="selectedIds.length < pagedAlarms.length">
          全选本页
        </el-button>
        <el-button size="small" @click="selectedIds = []" v-else>
          取消全选
        </el-button>
      </div>
      <div class="action-right" v-if="selectedIds.length > 0">
        <span class="selected-hint">已选 {{ selectedIds.length }} 条</span>
        <el-button size="small" type="success" @click="batchProcess('confirmed')">
          <el-icon :size="14"><Check /></el-icon> 批量确认
        </el-button>
        <el-button size="small" type="warning" @click="batchProcess('false_positive')">
          <el-icon :size="14"><Close /></el-icon> 批量误报
        </el-button>
        <el-button size="small" @click="batchDownloadImages">
          <el-icon :size="14"><PictureFilled /></el-icon> 下载图片
        </el-button>
        <el-button size="small" type="danger" @click="batchDelete">
          <el-icon :size="14"><Delete /></el-icon> 批量删除
        </el-button>
      </div>
    </div>

    <!-- Card View -->
    <div v-if="viewMode === 'card'" class="alarm-grid" v-loading="loading">
      <div v-for="alarm in pagedAlarms" :key="alarm.id" class="alarm-card panel-card glow-border"
        :class="{ selected: selectedIds.includes(alarm.id) }"
        @click.exact="toggleSelect(alarm.id)"
        @click.ctrl="toggleSelect(alarm.id)">
        <div class="card-check">
          <el-checkbox :model-value="selectedIds.includes(alarm.id)" @click.stop @change="toggleSelect(alarm.id)" />
        </div>
        <div class="card-image" @dblclick.stop="showDetail(alarm)">
          <img v-if="alarm.has_snapshot" :src="`/api/alarms/${alarm.id}/snapshot`" class="snap-img" loading="lazy" />
          <div v-else class="no-image"><span>暂无图片</span></div>
          <span class="level-badge" :class="alarm.danger_level">{{ alarm.level_text }}</span>
        </div>
        <div class="card-footer">
          <span class="footer-species">
            <span class="dot" :style="{ background: speciesColor(alarm.species) }"></span>
            {{ alarm.species }}
          </span>
          <span class="footer-conf">{{ Math.round(alarm.confidence * 100) }}%</span>
          <span class="footer-time">{{ alarm.alarm_time?.slice(11, 19) || alarm.alarm_time }}</span>
        </div>
        <div class="card-hover">
          <span>体长 {{ alarm.length_cm }}cm</span>
          <span>{{ alarm.camera_name }}</span>
        </div>
        <div class="card-status-tag" :class="alarm.processed_status">
          {{ alarm.processed_status_text }}
        </div>
      </div>
      <div v-if="filteredAlarms.length === 0 && !loading" class="empty-state">暂无告警记录</div>
    </div>

    <!-- Table View -->
    <div v-else class="table-wrap panel-card" v-loading="loading">
      <el-table :data="pagedAlarms" stripe size="small" style="width:100%" @selection-change="onTableSelect"
        ref="tableRef" row-key="id">
        <el-table-column type="selection" width="40" />
        <el-table-column label="快照" width="80">
          <template #default="{ row }">
            <img v-if="row.has_snapshot" :src="`/api/alarms/${row.id}/snapshot`"
              class="table-thumb" @click="showDetail(row)" />
            <span v-else class="no-thumb">-</span>
          </template>
        </el-table-column>
        <el-table-column label="数据源" width="75" prop="data_source" />
        <el-table-column label="检测时间" width="150" prop="alarm_time" />
        <el-table-column label="站点" width="90" prop="camera_name" />
        <el-table-column label="鱼类" width="70" prop="species" />
        <el-table-column label="尾数" width="50" prop="count" />
        <el-table-column label="全长(cm)" width="70" prop="length_cm" />
        <el-table-column label="置信度" width="70">
          <template #default="{ row }">{{ Math.round(row.confidence * 100) }}%</template>
        </el-table-column>
        <el-table-column label="等级" width="60">
          <template #default="{ row }">
            <span class="level-tag" :class="row.danger_level">{{ row.level_text }}</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="70">
          <template #default="{ row }">
            <span class="status-tag" :class="row.processed_status">{{ row.processed_status_text }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" link @click="showDetail(row)">查看</el-button>
            <el-button v-if="row.processed_status === 'unprocessed'" size="small" type="success" link
              @click="quickProcess(row.id, 'confirmed')">确认</el-button>
            <el-button v-else size="small" link @click="quickProcess(row.id, 'reset')">重置</el-button>
            <el-button size="small" link @click="downloadAlarmImage(row)" v-if="row.has_snapshot">
              <el-icon :size="13"><Download /></el-icon>
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      <div v-if="filteredAlarms.length === 0 && !loading" class="empty-state">暂无告警记录</div>
    </div>

    <!-- Pagination -->
    <div class="pagination-wrap" v-if="totalPages > 1">
      <el-pagination v-model:current-page="currentPage" :page-size="pageSize" :total="filteredAlarms.length"
        layout="prev, pager, next" background small />
    </div>

    <!-- Detail Dialog -->
    <el-dialog v-model="detailVisible" title="告警详情" width="800px" destroy-on-close>
      <div v-if="detailAlarm" class="detail-body">
        <div class="detail-image-area">
          <img v-if="detailAlarm.has_snapshot && !detailShowOriginal"
            :src="`/api/alarms/${detailAlarm.id}/snapshot`" class="detail-img" />
          <img v-else-if="detailAlarm.has_original && detailShowOriginal"
            :src="`/api/alarms/${detailAlarm.id}/original`" class="detail-img" />
          <div v-else class="no-image" style="height:300px"><span>暂无图片</span></div>
          <div class="image-toolbar" v-if="detailAlarm.has_snapshot || detailAlarm.has_original">
            <div class="image-toggle" v-if="detailAlarm.has_snapshot && detailAlarm.has_original">
              <button :class="{ active: !detailShowOriginal }" @click="detailShowOriginal = false">检测图</button>
              <button :class="{ active: detailShowOriginal }" @click="detailShowOriginal = true">原图</button>
            </div>
            <button class="download-img-btn" @click="downloadDetailImage()" title="下载当前图片">
              <el-icon :size="14"><Download /></el-icon>
            </button>
          </div>
        </div>
        <div class="detail-info">
          <div class="info-grid">
            <div class="info-item"><label>鱼类</label><span class="species-name">{{ detailAlarm.species }}</span></div>
            <div class="info-item"><label>置信度</label><span>{{ Math.round(detailAlarm.confidence * 100) }}%</span></div>
            <div class="info-item"><label>全长</label><span>{{ detailAlarm.length_cm }} cm</span></div>
            <div class="info-item"><label>尾数</label><span>{{ detailAlarm.count }}</span></div>
            <div class="info-item"><label>检测时间</label><span>{{ detailAlarm.alarm_time }}</span></div>
            <div class="info-item"><label>数据源</label><span>{{ detailAlarm.data_source }}</span></div>
            <div class="info-item"><label>摄像头</label><span>{{ detailAlarm.camera_name }}</span></div>
            <div class="info-item"><label>告警类型</label><span>{{ detailAlarm.alarm_type || '普通检测' }}</span></div>
            <div class="info-item"><label>等级</label><span class="level-tag" :class="detailAlarm.danger_level">{{ detailAlarm.level_text }}</span></div>
            <div class="info-item"><label>状态</label><span class="status-tag" :class="detailAlarm.processed_status">{{ detailAlarm.processed_status_text }}</span></div>
            <div class="info-item" v-if="detailAlarm.processed_by"><label>处理人</label><span>{{ detailAlarm.processed_by }}</span></div>
            <div class="info-item" v-if="detailAlarm.processed_time"><label>处理时间</label><span>{{ detailAlarm.processed_time }}</span></div>
            <div class="info-item full-width" v-if="detailAlarm.processed_opinion"><label>处理意见</label><span>{{ detailAlarm.processed_opinion }}</span></div>
          </div>
          <!-- Processing panel -->
          <div class="process-panel">
            <h4>人工处理</h4>
            <div class="process-form">
              <el-input v-model="processForm.handler" size="small" placeholder="处理人" style="width:120px" />
              <el-input v-model="processForm.opinion" size="small" placeholder="处理意见" style="width:200px" />
              <div class="process-btns">
                <el-button size="small" type="success" @click="doProcess('confirm')" :loading="processing">确认</el-button>
                <el-button size="small" type="warning" @click="doProcess('false_positive')" :loading="processing">误报</el-button>
                <el-button size="small" @click="doProcess('reset')" :loading="processing">重置</el-button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Download, Document, Grid, List, Check, Close, Delete, PictureFilled } from '@element-plus/icons-vue'
import { speciesColor, ALL_SPECIES as allSpeciesList } from '../utils/speciesColors'
import { useCountUp } from '../composables/useCountUp'

interface AlarmRecord {
  id: number
  camera_id: number
  camera_name: string
  data_source: string
  ip_address: string
  species: string
  confidence: number
  bbox_x1: number
  bbox_y1: number
  bbox_x2: number
  bbox_y2: number
  length_cm: number
  count: number
  detection_type: string
  danger_level: string
  level_text: string
  alarm_type: string
  processed_status: string
  processed_status_text: string
  processed_by: string
  processed_opinion: string
  processed_time: string
  alarm_time: string
  has_snapshot: boolean
  has_original: boolean
}

const viewMode = ref<'card' | 'table'>('card')
const loading = ref(false)
const processing = ref(false)
const currentPage = ref(1)
const pageSize = ref(36)
const totalRecords = ref(0)
const unprocessedCount = ref(0)
const alarms = ref<AlarmRecord[]>([])
const selectedIds = ref<number[]>([])
const tableRef = ref<any>(null)

const allSpecies = allSpeciesList

// Filters
const filters = reactive({
  data_source: '',
  detection_type: '',
  danger_level: '',
  processed_status: '',
  species: '',
  start_time: '',
  end_time: '',
  search: '',
})

// Detail dialog
const detailVisible = ref(false)
const detailAlarm = ref<AlarmRecord | null>(null)
const detailShowOriginal = ref(false)
const processForm = reactive({ handler: '', opinion: '' })

async function fetchAlarms() {
  loading.value = true
  try {
    const params = new URLSearchParams({ limit: '500' })
    if (filters.data_source) params.set('data_source', filters.data_source)
    if (filters.detection_type) params.set('detection_type', filters.detection_type)
    if (filters.danger_level) params.set('danger_level', filters.danger_level)
    if (filters.processed_status) params.set('processed_status', filters.processed_status)
    if (filters.species) params.set('species', filters.species)
    if (filters.start_time) params.set('start_time', formatDateTime(filters.start_time))
    if (filters.end_time) params.set('end_time', formatDateTime(filters.end_time))
    if (filters.search) params.set('search', filters.search)
    const res = await fetch(`/api/alarms?${params}`)
    if (res.ok) {
      const data = await res.json()
      alarms.value = data.items
      totalRecords.value = data.total
    }
  } catch { /* silent */ }
  finally {
    loading.value = false
    currentPage.value = 1
  }
}

async function fetchStats() {
  try {
    const res = await fetch('/api/alarms/statistics')
    if (res.ok) {
      const s = await res.json()
      unprocessedCount.value = s.unprocessed
    }
  } catch { /* silent */ }
}

function doSearch() {
  selectedIds.value = []
  fetchAlarms()
}

function resetFilters() {
  filters.data_source = ''
  filters.detection_type = ''
  filters.danger_level = ''
  filters.processed_status = ''
  filters.species = ''
  filters.start_time = ''
  filters.end_time = ''
  filters.search = ''
  doSearch()
}

function formatDateTime(val: any): string {
  if (!val) return ''
  const d = new Date(val)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

const filteredAlarms = computed(() => alarms.value)

const totalPages = computed(() => Math.ceil(filteredAlarms.value.length / pageSize.value))

const pagedAlarms = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return filteredAlarms.value.slice(start, start + pageSize.value)
})

// Selection
function toggleSelect(id: number) {
  const idx = selectedIds.value.indexOf(id)
  if (idx >= 0) selectedIds.value.splice(idx, 1)
  else selectedIds.value.push(id)
}

function selectAll() {
  selectedIds.value = pagedAlarms.value.map(a => a.id)
}

function onTableSelect(rows: AlarmRecord[]) {
  selectedIds.value = rows.map(r => r.id)
}

// Download helpers
function downloadBlob(url: string, filename: string) {
  fetch(url)
    .then(r => r.blob())
    .then(blob => {
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      a.download = filename
      a.click()
      URL.revokeObjectURL(a.href)
    })
    .catch(() => ElMessage.error('下载失败'))
}

function downloadAlarmImage(alarm: AlarmRecord) {
  const ts = alarm.alarm_time?.replace(/[:\s]/g, '_') || alarm.id
  downloadBlob(`/api/alarms/${alarm.id}/snapshot`, `${alarm.species}_${ts}.jpg`)
}

function downloadDetailImage() {
  if (!detailAlarm.value) return
  const isOrig = detailShowOriginal.value
  const endpoint = isOrig ? 'original' : 'snapshot'
  const ts = detailAlarm.value.alarm_time?.replace(/[:\s]/g, '_') || detailAlarm.value.id
  downloadBlob(`/api/alarms/${detailAlarm.value.id}/${endpoint}`, `${detailAlarm.value.species}_${ts}${isOrig ? '_原图' : ''}.jpg`)
}

function batchDownloadImages() {
  const selected = alarms.value.filter(a => selectedIds.value.includes(a.id) && a.has_snapshot)
  if (selected.length === 0) {
    ElMessage.warning('所选记录无可下载图片')
    return
  }
  ElMessage.info(`正在下载 ${selected.length} 张图片...`)
  // Download sequentially with small delay to avoid browser blocking
  selected.forEach((a, i) => {
    setTimeout(() => downloadAlarmImage(a), i * 300)
  })
}

// Export JSON
function exportJSON() {
  if (alarms.value.length === 0) return
  const data = alarms.value.map(a => ({
    id: a.id,
    camera_name: a.camera_name,
    data_source: a.data_source,
    ip_address: a.ip_address,
    species: a.species,
    confidence: Math.round(a.confidence * 100) / 100,
    length_cm: a.length_cm,
    count: a.count,
    detection_type: a.detection_type,
    danger_level: a.danger_level,
    alarm_type: a.alarm_type,
    processed_status: a.processed_status,
    processed_by: a.processed_by,
    processed_opinion: a.processed_opinion,
    processed_time: a.processed_time,
    alarm_time: a.alarm_time,
    bbox: { x1: a.bbox_x1, y1: a.bbox_y1, x2: a.bbox_x2, y2: a.bbox_y2 },
  }))
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const el = document.createElement('a')
  el.href = url; el.download = `alarms_${new Date().toISOString().slice(0, 10)}.json`
  el.click()
  URL.revokeObjectURL(url)
}

// Detail
function showDetail(alarm: AlarmRecord) {
  detailAlarm.value = alarm
  detailShowOriginal.value = false
  processForm.handler = ''
  processForm.opinion = ''
  detailVisible.value = true
}

async function doProcess(action: string) {
  if (!detailAlarm.value) return
  processing.value = true
  try {
    const res = await fetch(`/api/alarms/${detailAlarm.value.id}/process`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action, handler: processForm.handler, opinion: processForm.opinion }),
    })
    if (res.ok) {
      const result = await res.json()
      const statusMap: Record<string, string> = {
        confirmed: '已确认', false_positive: '误报', unprocessed: '未处理',
      }
      if (detailAlarm.value) {
        detailAlarm.value.processed_status = result.status
        detailAlarm.value.processed_status_text = statusMap[result.status] || result.status
      }
      ElMessage.success(action === 'confirm' ? '已确认' : action === 'false_positive' ? '已标记误报' : '已重置')
      fetchStats()
      fetchAlarms()
    }
  } catch { ElMessage.error('操作失败') }
  finally { processing.value = false }
}

async function quickProcess(id: number, action: string) {
  try {
    const statusMap: Record<string, string> = { confirmed: '已确认', false_positive: '误报', reset: '未处理' }
    const res = await fetch(`/api/alarms/${id}/process`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action, handler: '', opinion: '' }),
    })
    if (res.ok) {
      ElMessage.success(statusMap[action] || '操作成功')
      fetchStats()
      fetchAlarms()
    }
  } catch { ElMessage.error('操作失败') }
}

async function batchProcess(status: string) {
  if (selectedIds.value.length === 0) return
  try {
    const res = await fetch('/api/alarms/batch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'process', ids: selectedIds.value, status }),
    })
    if (res.ok) {
      ElMessage.success(`已处理 ${selectedIds.value.length} 条`)
      selectedIds.value = []
      fetchStats()
      fetchAlarms()
    }
  } catch { ElMessage.error('批量处理失败') }
}

async function batchDelete() {
  if (selectedIds.value.length === 0) return
  try {
    await ElMessageBox.confirm(`确定删除 ${selectedIds.value.length} 条记录？此操作不可恢复。`, '确认删除', {
      type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消',
    })
    const res = await fetch('/api/alarms/batch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'delete', ids: selectedIds.value }),
    })
    if (res.ok) {
      const data = await res.json()
      ElMessage.success(`已删除 ${data.deleted} 条`)
      selectedIds.value = []
      fetchStats()
      fetchAlarms()
    }
  } catch { /* cancelled */ }
}

function exportCSV() {
  if (alarms.value.length === 0) return
  const header = 'ID,数据源,摄像头,检测时间,鱼类,尾数,全长(cm),置信度,等级,状态,处理人,处理时间\n'
  const rows = alarms.value.map(a =>
    [a.id, a.data_source, a.camera_name, a.alarm_time, a.species, a.count,
      a.length_cm, Math.round(a.confidence * 100) + '%', a.level_text,
      a.processed_status_text, a.processed_by, a.processed_time].join(',')
  ).join('\n')
  const blob = new Blob(['﻿' + header + rows], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url; a.download = `alarms_${new Date().toISOString().slice(0, 10)}.csv`
  a.click()
  URL.revokeObjectURL(url)
}

// CountUp animations
const { displayValue: displayTotal, setValue: setTotal } = useCountUp(300)
const { displayValue: displayUnprocessed, setValue: setUnprocessed } = useCountUp(300)

watch(totalRecords, (v) => setTotal(v))
watch(unprocessedCount, (v) => setUnprocessed(v))

onMounted(() => {
  fetchAlarms()
  fetchStats()
})
</script>

<style lang="scss" scoped>
.alarms-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-height: 0;
}

/* ---- Top Bar ---- */
.top-bar {
  padding: 10px 14px;
  flex-shrink: 0;
}

.top-row {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 10px;
}

.page-title {
  font-size: 18px;
  color: var(--text-primary);
  margin: 0;
  flex-shrink: 0;
}

.alarm-summary {
  font-size: 13px;
  color: var(--text-secondary);

  strong {
    color: var(--text-primary);
    font-size: 15px;
  }

  .unprocessed {
    color: var(--accent-red);
    font-size: 15px;
  }
}

.top-actions {
  margin-left: auto;
  display: flex;
  gap: 6px;
  flex-shrink: 0;
}

.filter-row {
  display: flex;
  gap: 6px;
  align-items: center;
  flex-wrap: wrap;
}

/* ---- Action Bar ---- */
.action-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-shrink: 0;
}

.action-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.action-right {
  display: flex;
  align-items: center;
  gap: 6px;
}

.selected-hint {
  font-size: 12px;
  color: var(--accent-cyan);
  font-weight: 500;
}

/* ---- Grid (Card View) ---- */
.alarm-grid {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  grid-template-rows: repeat(6, 1fr);
  gap: 8px;
  flex: 1;
  min-height: 0;
}

.alarm-card {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  padding: 0;
  position: relative;
  cursor: pointer;
  transition: transform 0.2s, border-color 0.2s;

  &:hover {
    transform: translateY(-2px);
    border-color: var(--accent-cyan);
  }

  &.selected {
    border-color: var(--accent-cyan);
    box-shadow: 0 0 12px rgba(0, 212, 255, 0.3);
  }
}

.card-check {
  position: absolute;
  top: 4px;
  right: 4px;
  z-index: 3;
}

.card-image {
  flex: 1;
  min-height: 0;
  position: relative;
  background: #000;
}

.snap-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.no-image {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: rgba(255, 255, 255, 0.25);
  font-size: 12px;
  background: rgba(0, 0, 0, 0.3);
}

.level-badge {
  position: absolute;
  top: 4px;
  left: 4px;
  padding: 1px 7px;
  border-radius: 3px;
  font-size: 10px;
  font-weight: 500;

  &.critical { background: rgba(255, 68, 85, 0.75); color: #fff; }
  &.warning  { background: rgba(255, 170, 0, 0.75); color: #000; }
  &.info     { background: rgba(24, 144, 255, 0.75); color: #fff; }
}

.card-status-tag {
  position: absolute;
  bottom: 32px;
  right: 4px;
  padding: 1px 6px;
  border-radius: 3px;
  font-size: 10px;

  &.unprocessed    { background: rgba(255, 170, 0, 0.7); color: #000; }
  &.confirmed      { background: rgba(0, 255, 136, 0.7); color: #000; }
  &.false_positive { background: rgba(255, 68, 85, 0.7); color: #fff; }
}

/* Footer */
.card-footer {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 5px 8px;
  background: rgba(0, 0, 0, 0.5);
  flex-shrink: 0;
  font-size: 11px;
}

.dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  flex-shrink: 0;
}

.footer-species {
  flex: 1;
  font-weight: 500;
  color: var(--text-primary);
  display: flex;
  align-items: center;
  gap: 4px;
}

.footer-conf {
  color: var(--accent-cyan);
  font-weight: bold;
}

.footer-time {
  color: var(--text-secondary);
}

/* Hover overlay */
.card-hover {
  position: absolute;
  bottom: 30px;
  left: 0;
  right: 0;
  display: flex;
  justify-content: center;
  gap: 12px;
  opacity: 0;
  transition: opacity 0.2s;
  pointer-events: none;
  font-size: 11px;
  color: #fff;
  background: rgba(0, 0, 0, 0.65);
  padding: 4px 10px;

  .alarm-card:hover & { opacity: 1; }
}

/* ---- Table ---- */
.table-wrap {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: 0;
}

.table-thumb {
  width: 56px;
  height: 36px;
  object-fit: cover;
  border-radius: 3px;
  cursor: pointer;

  &:hover { outline: 2px solid var(--accent-cyan); }
}

.no-thumb {
  color: var(--text-secondary);
  font-size: 11px;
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

/* ---- Detail Dialog ---- */
.detail-body {
  display: flex;
  gap: 20px;
  max-height: 520px;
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
  max-height: 400px;
  object-fit: contain;
}

.image-toolbar {
  position: absolute;
  top: 6px;
  right: 6px;
  display: flex;
  gap: 4px;
  align-items: center;
}

.image-toggle {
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

.download-img-btn {
  background: rgba(0, 200, 100, 0.25);
  border: 1px solid rgba(0, 200, 100, 0.3);
  color: #00cc66;
  padding: 3px 7px;
  border-radius: 3px;
  cursor: pointer;
  display: flex;
  align-items: center;

  &:hover {
    background: rgba(0, 200, 100, 0.4);
    border-color: #00cc66;
  }
}

.detail-info {
  flex: 1;
  min-width: 280px;
  display: flex;
  flex-direction: column;
  gap: 12px;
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
    span  { color: var(--text-primary); }

    &.full-width { grid-column: 1 / -1; }
  }
}

.species-name {
  font-weight: 600;
  font-size: 15px !important;
  color: var(--accent-cyan) !important;
}

.process-panel {
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  padding-top: 12px;

  h4 { margin: 0 0 8px; font-size: 13px; color: var(--text-primary); }
}

.process-form {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}

.process-btns {
  display: flex;
  gap: 6px;
}

/* Empty & Pagination */
.empty-state {
  grid-column: 1 / -1;
  text-align: center;
  color: var(--text-secondary);
  padding: 80px 0;
  font-size: 14px;
}

.pagination-wrap {
  display: flex;
  justify-content: center;
  flex-shrink: 0;
  padding: 4px 0;
}
</style>
