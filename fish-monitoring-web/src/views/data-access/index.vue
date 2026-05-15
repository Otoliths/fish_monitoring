<template>
  <div class="data-access-page">
    <!-- Tab bar -->
    <div class="type-tabs">
      <button
        v-for="tab in tabs"
        :key="tab.type"
        class="type-tab"
        :class="{ active: activeTab === tab.type }"
        @click="activeTab = tab.type"
      >
        <el-icon><component :is="tab.icon" /></el-icon>
        <span>{{ tab.label }}</span>
        <span class="tab-count">{{ countByType(tab.type) }}</span>
      </button>
    </div>

    <!-- Toolbar -->
    <div class="toolbar">
      <div class="toolbar-left">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索名称 / IP / 地址..."
          size="small"
          class="search-input"
          clearable
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-select v-model="protocolFilter" size="small" class="filter-select">
          <el-option label="全部协议" value="" />
          <el-option label="RTSP" value="rtsp" />
          <el-option label="RTMP" value="rtmp" />
          <el-option label="HLS" value="hls" />
          <el-option label="FLV" value="flv" />
          <el-option label="GB28181" value="gb28181" />
        </el-select>
        <el-select v-model="statusFilter" size="small" class="filter-select">
          <el-option label="全部状态" value="" />
          <el-option label="在线" value="online" />
          <el-option label="离线" value="offline" />
        </el-select>
        <el-select v-model="enabledFilter" size="small" class="filter-select">
          <el-option label="全部启停" value="" />
          <el-option label="已启用" value="enabled" />
          <el-option label="已停用" value="disabled" />
        </el-select>
      </div>
      <div class="toolbar-right">
        <el-button size="small" @click="batchEnable" :disabled="selectedRows.length === 0">
          <el-icon><VideoPlay /></el-icon> 批量启用
        </el-button>
        <el-button size="small" @click="batchDisable" :disabled="selectedRows.length === 0">
          <el-icon><VideoPause /></el-icon> 批量停用
        </el-button>
        <el-button size="small" @click="refreshData">
          <el-icon><Refresh /></el-icon> 刷新
        </el-button>
        <el-button type="primary" size="small" @click="openAdd">
          <el-icon><Plus /></el-icon> 新增数据源
        </el-button>
      </div>
    </div>

    <!-- Table -->
    <div class="table-wrap">
      <el-table
        :data="filteredData"
        v-loading="store.loading"
        element-loading-text="加载数据源..."
        element-loading-background="rgba(10,22,40,0.7)"
        @selection-change="onSelectionChange"
        row-key="id"
        size="small"
        class="dark-table"
        :row-class-name="rowClassName"
        height="100%"
      >
        <el-table-column type="selection" width="40" />
        <el-table-column label="名称" min-width="160">
          <template #default="{ row }">
            <div class="cell-name">
              <span class="type-badge" :class="row.type">{{ typeLabel(row.type) }}</span>
              <span class="source-name">{{ row.name }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="协议" width="80">
          <template #default="{ row }">
            <span class="protocol-tag">{{ row.protocol.toUpperCase() }}</span>
          </template>
        </el-table-column>
        <el-table-column label="地址/IP" min-width="180">
          <template #default="{ row }">
            <span class="mono-text">{{ displayAddress(row) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="在线状态" width="90">
          <template #default="{ row }">
            <span class="online-dot" :class="row.onlineStatus"></span>
            <span class="status-text">{{ onlineLabel(row.onlineStatus) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="运行状态" width="90">
          <template #default="{ row }">
            <span class="run-tag" :class="row.status">{{ runLabel(row.status) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="启用" width="60">
          <template #default="{ row }">
            <el-switch
              :model-value="row.enabled"
              size="small"
              @change="(val: boolean) => toggleEnable(row, val)"
            />
          </template>
        </el-table-column>
        <el-table-column label="绑定算法" min-width="140">
          <template #default="{ row }">
            <span v-if="row.algorithmName" class="algo-link">
              <el-icon><Connection /></el-icon> {{ row.algorithmName }}
            </span>
            <span v-else class="text-muted">未绑定</span>
          </template>
        </el-table-column>
        <el-table-column label="检测频率" width="80">
          <template #default="{ row }">
            {{ row.type === 'video' ? (row.detectFrequency === 0 ? '逐帧' : row.detectFrequency + 's') : row.detectFrequency + 's' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="openEdit(row)">编辑</el-button>
            <el-button link type="primary" size="small" @click="handleTest(row)"
              :loading="testingId === row.id">
              测试
            </el-button>
            <el-button v-if="row.type === 'gb28181' && row.onlineStatus === 'online'"
              link type="primary" size="small" @click="showChannels(row)">
              通道
            </el-button>
            <el-popconfirm title="确定删除？" @confirm="handleDelete(row.id)">
              <template #reference>
                <el-button link type="danger" size="small">删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- Status bar -->
    <div class="status-bar">
      <span>共 <b>{{ totalCount }}</b> 条</span>
      <span class="sep">|</span>
      <span class="st-online">在线 <b>{{ onlineCount }}</b></span>
      <span class="sep">|</span>
      <span class="st-enabled">启用 <b>{{ enabledCount }}</b></span>
      <span class="sep">|</span>
      <span class="st-error">异常 <b>{{ errorCount }}</b></span>
    </div>

    <!-- Editor Drawer -->
    <el-drawer
      v-model="showEditor"
      :title="editingSource ? '编辑数据源' : '新增数据源'"
      size="480px"
      class="dark-drawer"
    >
      <div class="editor-form">
        <!-- Common fields -->
        <div class="form-section">
          <div class="section-title">基础信息</div>
          <el-form label-position="top" size="small">
            <el-form-item label="名称">
              <el-input v-model="form.name" placeholder="输入数据源名称" />
            </el-form-item>

            <!-- Camera-specific -->
            <template v-if="activeTab === 'camera'">
              <el-form-item label="协议">
                <el-select v-model="form.protocol">
                  <el-option label="RTSP" value="rtsp" />
                  <el-option label="RTMP" value="rtmp" />
                  <el-option label="HTTP" value="http" />
                </el-select>
              </el-form-item>
              <el-row :gutter="12">
                <el-col :span="16">
                  <el-form-item label="IP 地址">
                    <el-input v-model="form.ip" placeholder="192.168.1.100" />
                  </el-form-item>
                </el-col>
                <el-col :span="8">
                  <el-form-item label="端口">
                    <el-input-number v-model="form.port" :min="1" :max="65535" controls-position="right" />
                  </el-form-item>
                </el-col>
              </el-row>
              <el-row :gutter="12">
                <el-col :span="12">
                  <el-form-item label="账号">
                    <el-input v-model="form.username" placeholder="admin" />
                  </el-form-item>
                </el-col>
                <el-col :span="12">
                  <el-form-item label="密码">
                    <el-input v-model="form.password" type="password" show-password placeholder="输入密码" />
                  </el-form-item>
                </el-col>
              </el-row>
              <el-form-item label="品牌">
                <el-select v-model="form.brand">
                  <el-option label="海康威视" value="海康威视" />
                  <el-option label="大华" value="大华" />
                  <el-option label="宇视" value="宇视" />
                  <el-option label="天地伟业" value="天地伟业" />
                  <el-option label="其他" value="其他" />
                </el-select>
              </el-form-item>
              <el-form-item label="编码格式">
                <el-select v-model="form.codec">
                  <el-option label="H.264" value="h264" />
                  <el-option label="H.265" value="h265" />
                </el-select>
              </el-form-item>
              <el-row :gutter="12">
                <el-col :span="12">
                  <el-form-item label="主码流">
                    <el-input v-model="form.mainStream" placeholder="/streaming/channels/1" />
                  </el-form-item>
                </el-col>
                <el-col :span="12">
                  <el-form-item label="子码流">
                    <el-input v-model="form.subStream" placeholder="/streaming/channels/2" />
                  </el-form-item>
                </el-col>
              </el-row>
              <el-button size="small" type="primary" plain @click="generateStreamUrl">
                <el-icon><MagicStick /></el-icon> 自动生成流地址
              </el-button>
              <el-form-item v-if="form.streamUrl" label="生成地址" style="margin-top:10px">
                <div class="mono-box">{{ form.streamUrl }}</div>
              </el-form-item>
            </template>

            <!-- Stream-specific -->
            <template v-if="activeTab === 'stream'">
              <el-form-item label="流地址">
                <el-input v-model="form.streamUrl" placeholder="rtsp://... 或 rtmp://... 或 https://...m3u8" @input="detectProtocol" />
              </el-form-item>
              <el-form-item label="识别协议">
                <span class="protocol-tag large">{{ form.protocol.toUpperCase() }}</span>
                <span v-if="streamUrlError" class="error-hint">{{ streamUrlError }}</span>
              </el-form-item>
              <el-form-item label="预览">
                <div v-if="!previewActive" class="preview-placeholder">
                  <el-icon :size="32"><VideoCamera /></el-icon>
                  <p>流地址验证通过后可预览</p>
                  <el-button size="small" type="primary" :disabled="!form.streamUrl" @click="startPreview">
                    <el-icon><VideoPlay /></el-icon> 开始预览
                  </el-button>
                </div>
                <div v-else class="preview-active">
                  <div class="preview-toolbar">
                    <span class="preview-label">{{ form.protocol.toUpperCase() }}</span>
                    <el-button size="small" type="danger" plain @click="stopPreview">
                      <el-icon><VideoPause /></el-icon> 停止
                    </el-button>
                  </div>
                  <div class="preview-video-wrap">
                    <img
                      v-if="form.protocol !== 'hls'"
                      :src="mjpegStreamUrl"
                      class="preview-video"
                      @error="onPreviewError"
                    />
                    <video
                      v-else
                      :src="form.streamUrl"
                      class="preview-video"
                      controls
                      autoplay
                      muted
                      @error="onPreviewError"
                    ></video>
                    <div v-if="previewError" class="preview-error-overlay">
                      <el-icon :size="24"><WarningFilled /></el-icon>
                      <p>{{ previewError }}</p>
                    </div>
                  </div>
                </div>
              </el-form-item>
            </template>

            <!-- GB28181-specific -->
            <template v-if="activeTab === 'gb28181'">
              <el-form-item label="SIP ID">
                <el-input v-model="form.sipId" placeholder="34020000002000000001" />
              </el-form-item>
              <el-row :gutter="12">
                <el-col :span="12">
                  <el-form-item label="SIP 域">
                    <el-input v-model="form.sipDomain" placeholder="3402000000" />
                  </el-form-item>
                </el-col>
                <el-col :span="12">
                  <el-form-item label="SIP 端口">
                    <el-input-number v-model="form.sipPort" :min="1" :max="65535" controls-position="right" />
                  </el-form-item>
                </el-col>
              </el-row>
              <el-form-item label="SIP 密码">
                <el-input v-model="form.sipPassword" type="password" show-password />
              </el-form-item>
              <div class="register-status" v-if="editingSource">
                <span class="reg-dot" :class="editingSource.status"></span>
                <span>{{ runLabel(editingSource.status) }}</span>
              </div>
              <!-- Channel list for registered devices -->
              <div v-if="editingSource && editingSource.channels && editingSource.channels.length > 0" class="channel-list">
                <div class="section-title">设备通道</div>
                <div v-for="ch in editingSource.channels" :key="ch.id" class="channel-item">
                  <span class="channel-dot" :class="ch.status"></span>
                  <span class="channel-name">{{ ch.name }}</span>
                  <el-tag v-if="ch.ptz" size="small" type="info">云台</el-tag>
                  <el-tag :type="ch.status === 'online' ? 'success' : 'info'" size="small">{{ ch.status === 'online' ? '在线' : '离线' }}</el-tag>
                </div>
              </div>
            </template>

            <!-- Video File-specific -->
            <template v-if="activeTab === 'video'">
              <el-form-item label="上传视频">
                <el-upload
                  drag
                  :auto-upload="false"
                  :on-change="handleFileChange"
                  :show-file-list="false"
                  accept=".mp4,.avi,.mkv,.mov,.flv,.wmv"
                  class="video-upload"
                >
                  <div class="upload-area">
                    <el-icon :size="28" class="upload-icon"><UploadFilled /></el-icon>
                    <p>拖拽或点击上传视频文件</p>
                    <p class="upload-hint">支持 .mp4 .avi .mkv .mov .flv，最大 2GB</p>
                  </div>
                </el-upload>
              </el-form-item>
              <el-form-item v-if="form.fileName" label="已选文件">
                <div class="file-info">
                  <span>{{ form.fileName }}</span>
                  <span class="file-size">{{ formatSize(form.fileSize) }}</span>
                </div>
              </el-form-item>
              <el-form-item v-if="uploading" label="上传进度">
                <el-progress :percentage="uploadProgress" :status="uploadProgress === 100 ? 'success' : ''" />
              </el-form-item>
              <el-form-item label="检测模式">
                <el-radio-group v-model="detectMode">
                  <el-radio :value="0">逐帧检测</el-radio>
                  <el-radio :value="5">按频率(秒)</el-radio>
                </el-radio-group>
              </el-form-item>
            </template>

            <!-- Algorithm binding (all types) -->
            <el-form-item label="绑定算法">
              <el-select v-model="form.algorithmId" placeholder="选择算法" clearable>
                <el-option
                  v-for="algo in algoStore.algorithms"
                  :key="algo.id"
                  :label="`${algo.displayName} (${algo.version})`"
                  :value="algo.id"
                />
              </el-select>
            </el-form-item>
            <!-- Custom inference params -->
            <el-form-item v-if="form.algorithmId && currentAlgoParams && Object.keys(currentAlgoParams).length > 0" label="自定义推理参数">
              <div class="inference-params">
                <div v-for="(v, k) in currentAlgoParams" :key="k" class="param-row">
                  <span class="param-key">{{ k }}</span>
                  <el-input
                    size="small"
                    :model-value="form.inferenceParams?.[k] ?? v"
                    @update:model-value="(val: string) => updateInferenceParam(k, val)"
                    class="param-input"
                  />
                </div>
              </div>
            </el-form-item>
            <el-form-item label="检测频率(秒)" v-if="activeTab !== 'video' || detectMode !== 0">
              <el-input-number v-model="form.detectFrequency" :min="0" :max="60" controls-position="right" />
            </el-form-item>
            <el-form-item label="启用">
              <el-switch v-model="form.enabled" />
            </el-form-item>
          </el-form>
        </div>
      </div>
      <template #footer>
        <el-button @click="showEditor = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSave">
          {{ editingSource ? '保存修改' : '确认添加' }}
        </el-button>
      </template>
    </el-drawer>

    <!-- Channels Dialog -->
    <el-dialog v-model="showChannelDialog" title="设备通道列表" width="420px" class="dark-dialog">
      <div v-if="channelSource" class="channel-list">
        <div v-for="ch in channelSource.channels" :key="ch.id" class="channel-item-dlg">
          <span class="channel-dot" :class="ch.status"></span>
          <span>{{ ch.name }}</span>
          <el-tag v-if="ch.ptz" size="small">云台</el-tag>
          <el-tag :type="ch.status === 'online' ? 'success' : 'info'" size="small" style="margin-left:auto">
            {{ ch.status === 'online' ? '在线' : '离线' }}
          </el-tag>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Search, Plus, VideoPlay, VideoPause, Refresh, VideoCamera,
  Connection, MagicStick, UploadFilled, Monitor, Film, DataBoard, FolderOpened,
  WarningFilled,
} from '@element-plus/icons-vue'
import type { DataSource, DataSourceType } from '../../types/data-source'
import { DATASOURCE_TYPE_LABELS, DATASOURCE_STATUS_LABELS, RUN_STATUS_LABELS, createDefaultDataSource } from '../../types/data-source'
import { useDataSourceStore } from '../../stores/dataSource'
import { useAlgorithmStore } from '../../stores/algorithm'
import type { AlgorithmMeta } from '../../types/algorithm'

const store = useDataSourceStore()
const algoStore = useAlgorithmStore()

// Tab
const tabs = [
  { type: 'camera' as DataSourceType, label: '摄像头', icon: Monitor },
  { type: 'stream' as DataSourceType, label: '视频流', icon: Film },
  { type: 'gb28181' as DataSourceType, label: 'GB28181', icon: DataBoard },
  { type: 'video' as DataSourceType, label: '视频文件', icon: FolderOpened },
]
const activeTab = ref<DataSourceType>('camera')

// Filters
const searchKeyword = ref('')
const protocolFilter = ref('')
const statusFilter = ref('')
const enabledFilter = ref('')

// Local UI state
const saving = ref(false)
const testingId = ref('')
const showEditor = ref(false)
const editingSource = ref<DataSource | null>(null)
const form = ref(createDefaultDataSource('camera'))
const streamUrlError = ref('')
const selectedRows = ref<DataSource[]>([])

// Video file state
const uploading = ref(false)
const uploadProgress = ref(0)
const detectMode = ref(5)

// Preview state
const previewActive = ref(false)
const previewError = ref('')
const mjpegStreamUrl = ref('/stream')

// Channel dialog
const showChannelDialog = ref(false)
const channelSource = ref<DataSource | null>(null)

// Labels
const typeLabel = (t: DataSourceType) => DATASOURCE_TYPE_LABELS[t]
const onlineLabel = (s: string) => DATASOURCE_STATUS_LABELS[s as keyof typeof DATASOURCE_STATUS_LABELS] || s
const runLabel = (s: string) => RUN_STATUS_LABELS[s as keyof typeof RUN_STATUS_LABELS] || s
const displayAddress = (row: DataSource) => {
  if (row.type === 'camera') return row.ip ? `${row.ip}:${row.port}` : row.streamUrl
  if (row.type === 'stream') return row.streamUrl
  if (row.type === 'gb28181') return `SIP: ${row.sipId}`
  if (row.type === 'video') return row.fileName
  return '--'
}
const formatSize = (bytes: number) => {
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  if (bytes < 1024 * 1024 * 1024) return (bytes / 1024 / 1024).toFixed(1) + ' MB'
  return (bytes / 1024 / 1024 / 1024).toFixed(1) + ' GB'
}
const rowClassName = ({ row }: { row: DataSource }) => {
  if (row.status === 'error') return 'row-error'
  if (row.onlineStatus === 'offline') return 'row-offline'
  return ''
}

// Computed
const filteredData = computed(() => {
  return store.dataSources.filter(d => {
    if (d.type !== activeTab.value) return false
    if (searchKeyword.value && !d.name.includes(searchKeyword.value) && !d.ip.includes(searchKeyword.value) && !d.streamUrl.includes(searchKeyword.value)) return false
    if (protocolFilter.value && d.protocol !== protocolFilter.value) return false
    if (statusFilter.value && d.onlineStatus !== statusFilter.value) return false
    if (enabledFilter.value === 'enabled' && !d.enabled) return false
    if (enabledFilter.value === 'disabled' && d.enabled) return false
    return true
  })
})
const totalCount = computed(() => store.dataSources.filter(d => d.type === activeTab.value).length)
const onlineCount = computed(() => store.dataSources.filter(d => d.type === activeTab.value && d.onlineStatus === 'online').length)
const enabledCount = computed(() => store.dataSources.filter(d => d.type === activeTab.value && d.enabled).length)
const errorCount = computed(() => store.dataSources.filter(d => d.type === activeTab.value && d.status === 'error').length)
const countByType = (type: DataSourceType) => store.dataSources.filter(d => d.type === type).length

// Selected algorithm's default params for custom inference editing
const currentAlgoParams = computed(() => {
  if (!form.value.algorithmId) return null
  const algo = algoStore.algorithms.find(a => a.id === form.value.algorithmId)
  return algo?.defaultParams || null
})

function updateInferenceParam(key: string, val: string) {
  if (!form.value.inferenceParams) {
    form.value.inferenceParams = {}
  }
  const numVal = Number(val)
  form.value.inferenceParams[key] = isNaN(numVal) ? val : numVal
}

// Actions
function onSelectionChange(rows: DataSource[]) { selectedRows.value = rows }

async function refreshData() {
  await store.fetchAll()
}

function openAdd() {
  editingSource.value = null
  form.value = createDefaultDataSource(activeTab.value)
  detectMode.value = 5
  streamUrlError.value = ''
  previewActive.value = false
  previewError.value = ''
  showEditor.value = true
}

function openEdit(row: DataSource) {
  editingSource.value = row
  form.value = { ...row }
  detectMode.value = row.detectFrequency === 0 ? 0 : row.detectFrequency
  streamUrlError.value = ''
  previewActive.value = false
  previewError.value = ''
  showEditor.value = true
}

async function handleSave() {
  saving.value = true
  try {
    // Resolve algorithm name
    if (form.value.algorithmId) {
      const algo = algoStore.algorithms.find(a => a.id === form.value.algorithmId)
      form.value.algorithmName = algo ? algo.displayName : ''
    } else {
      form.value.algorithmName = ''
    }
    if (activeTab.value === 'video') {
      form.value.detectFrequency = detectMode.value === 0 ? 0 : form.value.detectFrequency
    }
    if (editingSource.value) {
      await store.update(editingSource.value.id, form.value)
      ElMessage.success('更新成功')
    } else {
      form.value.type = activeTab.value
      await store.create(form.value)
      ElMessage.success('添加成功')
    }
    showEditor.value = false
    await refreshData()
  } catch {
    ElMessage.error('操作失败')
  } finally {
    saving.value = false
  }
}

async function handleDelete(id: string) {
  const ok = await store.remove(id)
  if (ok) {
    ElMessage.success('已删除')
    await refreshData()
  }
}

async function handleTest(row: DataSource) {
  testingId.value = row.id
  try {
    const result = await store.testConnection(row.id)
    if (result.success) ElMessage.success(result.message)
    else ElMessage.error(result.message)
  } catch {
    ElMessage.error('测试失败')
  } finally {
    testingId.value = ''
  }
}

async function toggleEnable(row: DataSource, val: boolean) {
  row.enabled = val
  row.onlineStatus = val ? 'online' : 'offline'
  row.status = val ? 'running' : 'idle'

  if (val) {
    const result = await store.startSource(row.id)
    if (!result.ok) {
      ElMessage.error('启动失败: ' + (result.message || '未知错误'))
      row.enabled = false
      row.onlineStatus = 'offline'
      row.status = 'idle'
      return
    }
    ElMessage.success('数据源已启动')
  } else {
    await store.stopSource(row.id)
    ElMessage.success('数据源已停止')
  }
}

async function batchEnable() {
  const ids = selectedRows.value.map(r => r.id)
  await store.batchEnable(ids)
  // Start capture pipeline for each source
  for (const id of ids) {
    await store.startSource(id)
  }
  ElMessage.success(`已启用 ${ids.length} 个数据源`)
  await refreshData()
}

async function batchDisable() {
  const ids = selectedRows.value.map(r => r.id)
  // Stop capture pipeline for each source
  for (const id of ids) {
    await store.stopSource(id)
  }
  await store.batchDisable(ids)
  ElMessage.success(`已停用 ${ids.length} 个数据源`)
  await refreshData()
}

function generateStreamUrl() {
  const f = form.value
  if (!f.ip || !f.port) {
    ElMessage.warning('请先填写 IP 和端口')
    return
  }
  const proto = f.protocol || 'rtsp'
  const auth = f.username && f.password ? `${f.username}:${f.password}@` : ''
  const chan = f.mainStream || 'streaming/channels/1'
  f.streamUrl = `${proto}://${auth}${f.ip}:${f.port}/${chan}`
}

function detectProtocol() {
  streamUrlError.value = ''
  const url = form.value.streamUrl.toLowerCase()
  if (!url) { form.value.protocol = 'rtsp'; return }
  if (url.startsWith('rtsp://')) form.value.protocol = 'rtsp'
  else if (url.startsWith('rtmp://')) form.value.protocol = 'rtmp'
  else if (url.includes('.m3u8')) form.value.protocol = 'hls'
  else if (url.startsWith('http')) form.value.protocol = 'http'
  else if (url.includes('.flv')) form.value.protocol = 'flv'
  else {
    streamUrlError.value = '无法识别流协议类型，请检查地址格式'
  }
}

function startPreview() {
  if (!form.value.streamUrl) return
  previewError.value = ''
  previewActive.value = true
}

function stopPreview() {
  previewActive.value = false
  previewError.value = ''
}

function onPreviewError() {
  if (form.value.protocol === 'hls') {
    previewError.value = 'HLS 流无法加载，请检查地址是否有效或网络连接'
  } else {
    previewError.value = 'MJPEG 预览流无法连接，请确认后端服务已启动'
  }
}

function handleFileChange(file: any) {
  const maxSize = 2 * 1024 * 1024 * 1024 // 2GB
  if (file.raw.size > maxSize) {
    ElMessage.error('文件大小不能超过 2GB')
    return
  }
  form.value.fileName = file.name
  form.value.fileSize = file.raw.size
  // Simulate upload progress
  uploading.value = true
  uploadProgress.value = 0
  const interval = setInterval(() => {
    uploadProgress.value += Math.random() * 25
    if (uploadProgress.value >= 100) {
      uploadProgress.value = 100
      uploading.value = false
      clearInterval(interval)
      ElMessage.success('上传完成')
    }
  }, 500)
}

function showChannels(row: DataSource) {
  channelSource.value = row
  showChannelDialog.value = true
}

watch(activeTab, () => {
  selectedRows.value = []
})

onMounted(async () => {
  await refreshData()
  await algoStore.fetchAll()
})
</script>

<style lang="scss" scoped>
.data-access-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

// Tabs
.type-tabs {
  display: flex;
  gap: 4px;
  margin-bottom: 16px;
  flex-shrink: 0;
}

.type-tab {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  border: 1px solid rgba(0, 150, 255, 0.2);
  border-radius: 6px 6px 0 0;
  background: transparent;
  color: var(--text-secondary);
  cursor: pointer;
  font-size: 13px;
  transition: all 0.2s;
  border-bottom: none;

  &:hover { background: rgba(0, 150, 255, 0.1); color: var(--text-primary); }
  &.active {
    background: rgba(0, 150, 255, 0.15);
    color: var(--accent-cyan);
    border-color: var(--accent-cyan);
    box-shadow: 0 -2px 8px rgba(0, 212, 255, 0.15);
  }
  .tab-count {
    font-size: 11px;
    background: rgba(255,255,255,0.08);
    padding: 1px 6px;
    border-radius: 8px;
    min-width: 18px;
    text-align: center;
  }
}

// Toolbar
.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-shrink: 0;
  margin-bottom: 12px;
  gap: 12px;
  flex-wrap: wrap;
}

.toolbar-left, .toolbar-right {
  display: flex;
  gap: 8px;
  align-items: center;
}

.search-input { width: 220px; }
.filter-select { width: 110px; }

// Table
.table-wrap {
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

.dark-table {
  :deep(.el-table__header th) {
    background: rgba(0, 150, 255, 0.08);
    color: var(--accent-cyan);
    border-color: rgba(0, 150, 255, 0.1);
    font-size: 12px;
  }
  :deep(.el-table__body td) {
    border-color: rgba(0, 150, 255, 0.06);
    color: var(--text-primary);
  }
  :deep(.el-table__body tr) {
    background: var(--bg-card);
    &:hover > td { background: rgba(0, 150, 255, 0.06) !important; }
    &.row-error { background: rgba(255, 68, 85, 0.06); }
    &.row-offline { background: rgba(255, 170, 0, 0.04); }
  }
  :deep(.el-loading-mask) { backdrop-filter: blur(2px); }
}

.cell-name {
  display: flex;
  align-items: center;
  gap: 8px;
}

.type-badge {
  font-size: 10px;
  padding: 1px 6px;
  border-radius: 3px;
  flex-shrink: 0;
  &.camera { background: rgba(0, 212, 255, 0.15); color: var(--accent-cyan); }
  &.stream { background: rgba(0, 136, 255, 0.15); color: var(--accent-blue); }
  &.gb28181 { background: rgba(0, 255, 136, 0.15); color: var(--accent-green); }
  &.video { background: rgba(255, 170, 0, 0.15); color: var(--accent-yellow); }
}

.source-name { font-weight: 500; }

.protocol-tag {
  font-size: 11px;
  font-family: 'JetBrains Mono', monospace;
  padding: 2px 6px;
  border-radius: 3px;
  background: rgba(0, 150, 255, 0.1);
  color: var(--accent-blue);
  &.large { font-size: 13px; padding: 4px 10px; }
}

.mono-text {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--text-secondary);
  word-break: break-all;
}

.online-dot {
  display: inline-block;
  width: 6px; height: 6px;
  border-radius: 50%;
  margin-right: 6px;
  &.online { background: var(--accent-green); box-shadow: 0 0 4px var(--accent-green); }
  &.offline { background: var(--text-secondary); }
  &.unknown { background: var(--accent-yellow); }
}

.status-text { font-size: 12px; }

.run-tag {
  font-size: 11px;
  padding: 1px 8px;
  border-radius: 10px;
  &.running { background: rgba(0,255,136,0.15); color: var(--accent-green); }
  &.idle { background: rgba(255,255,255,0.06); color: var(--text-secondary); }
  &.error { background: rgba(255,68,85,0.15); color: var(--accent-red); }
  &.registering { background: rgba(0,212,255,0.15); color: var(--accent-cyan); }
}

.algo-link {
  font-size: 12px;
  color: var(--accent-cyan);
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.text-muted { font-size: 12px; color: var(--text-tertiary, #556); }

// Status bar
.status-bar {
  display: flex;
  gap: 12px;
  align-items: center;
  padding: 10px 0 0 0;
  font-size: 12px;
  color: var(--text-secondary);
  flex-shrink: 0;
  b { color: var(--text-primary); }
  .sep { color: rgba(255,255,255,0.1); }
  .st-online b { color: var(--accent-green); }
  .st-enabled b { color: var(--accent-cyan); }
  .st-error b { color: var(--accent-red); }
}

// Editor drawer
.editor-form {
  padding: 0;
}

.form-section {
  .section-title {
    font-size: 14px;
    font-weight: 600;
    color: var(--accent-cyan);
    margin-bottom: 16px;
    padding-bottom: 8px;
    border-bottom: 1px solid rgba(0, 150, 255, 0.15);
  }
}

.mono-box {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  padding: 8px;
  background: rgba(0,0,0,0.3);
  border-radius: 4px;
  color: var(--accent-green);
  word-break: break-all;
}

.inference-params {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 8px;
  background: rgba(0,0,0,0.2);
  border-radius: 4px;
  border: 1px solid rgba(0,150,255,0.12);
}

.param-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.param-key {
  font-size: 12px;
  color: var(--accent-cyan);
  font-family: 'JetBrains Mono', monospace;
  min-width: 130px;
  flex-shrink: 0;
}

.param-input {
  width: 140px;
}

.error-hint {
  font-size: 12px;
  color: var(--accent-red);
  margin-left: 8px;
}

.preview-placeholder {
  width: 100%;
  height: 140px;
  background: rgba(0,0,0,0.3);
  border: 1px dashed rgba(0,150,255,0.2);
  border-radius: 6px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary);
  gap: 8px;
  p { font-size: 12px; margin: 0; }
}

.preview-active {
  width: 100%;
  border: 1px solid rgba(0,150,255,0.2);
  border-radius: 6px;
  overflow: hidden;
}

.preview-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 10px;
  background: rgba(0,150,255,0.08);
  border-bottom: 1px solid rgba(0,150,255,0.12);
}

.preview-label {
  font-size: 12px;
  font-family: 'JetBrains Mono', monospace;
  color: var(--accent-cyan);
}

.preview-video-wrap {
  position: relative;
  background: #000;
  min-height: 160px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.preview-video {
  width: 100%;
  height: auto;
  display: block;
}

.preview-error-overlay {
  position: absolute;
  inset: 0;
  background: rgba(0,0,0,0.75);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  color: var(--accent-red);
  p { font-size: 12px; margin: 0; color: var(--text-secondary); }
}

.register-status {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 12px;
  background: rgba(0,0,0,0.2);
  border-radius: 4px;
  font-size: 13px;
  margin-bottom: 12px;
  .reg-dot {
    width: 8px; height: 8px;
    border-radius: 50%;
    &.running { background: var(--accent-green); box-shadow: 0 0 6px var(--accent-green); }
    &.registering { background: var(--accent-cyan); animation: pulse 1s infinite; }
    &.error { background: var(--accent-red); }
    &.idle { background: var(--text-secondary); }
  }
}

.upload-area {
  padding: 16px 0;
  text-align: center;
  color: var(--text-secondary);
  p { margin: 4px 0; font-size: 13px; }
  .upload-icon { color: var(--accent-cyan); margin-bottom: 4px; }
  .upload-hint { font-size: 11px !important; color: var(--text-tertiary, #556) !important; }
}

.file-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 12px;
  background: rgba(0,0,0,0.2);
  border-radius: 4px;
  font-size: 13px;
  .file-size { font-size: 11px; color: var(--text-secondary); font-family: 'JetBrains Mono', monospace; }
}

// Channel lists
.channel-list {
  margin-top: 12px;
}
.channel-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  background: rgba(0,0,0,0.15);
  border-radius: 4px;
  margin-bottom: 6px;
  font-size: 13px;
}
.channel-item-dlg {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  background: rgba(0,0,0,0.2);
  border-radius: 6px;
  margin-bottom: 8px;
}
.channel-dot {
  width: 6px; height: 6px;
  border-radius: 50%;
  flex-shrink: 0;
  &.online { background: var(--accent-green); box-shadow: 0 0 4px var(--accent-green); }
  &.offline { background: var(--text-secondary); }
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

// Dark drawer override
:deep(.el-drawer) {
  background: var(--bg-primary);
  border-left: 1px solid var(--border-accent);
  .el-drawer__header { color: var(--accent-cyan); border-bottom: 1px solid rgba(0,150,255,0.15); margin-bottom: 0; }
  .el-drawer__body { padding: 20px; }
  .el-drawer__footer { border-top: 1px solid rgba(0,150,255,0.1); }
  .el-form-item__label { color: var(--text-secondary); }
  .el-input__wrapper, .el-input-number__wrapper, .el-select__wrapper { background: rgba(0,0,0,0.3); box-shadow: none; border: 1px solid rgba(0,150,255,0.15); }
}

:deep(.el-upload-dragger) {
  background: rgba(0,0,0,0.2);
  border: 1px dashed rgba(0,150,255,0.3);
}
</style>
