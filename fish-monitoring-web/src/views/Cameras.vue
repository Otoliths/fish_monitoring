<template>
  <div class="cameras-page">
    <div class="page-header">
      <h2 class="page-title">摄像头管理</h2>
      <div class="header-actions">
        <el-input
          v-model="searchText"
          placeholder="搜索摄像头..."
          size="small"
          class="search-input"
          clearable
        />
        <el-select v-model="statusFilter" size="small" class="status-select">
          <el-option label="全部状态" value="all" />
          <el-option label="在线" value="online" />
          <el-option label="离线" value="offline" />
        </el-select>
        <el-button type="primary" size="small" @click="showAddDialog = true">
          <el-icon><Plus /></el-icon>
          添加摄像头
        </el-button>
      </div>
    </div>

    <div class="camera-grid">
      <div v-for="cam in filteredCameras" :key="cam.id" class="camera-card panel-card glow-border">
        <div class="card-top">
          <div class="camera-name">{{ cam.name }}</div>
          <div class="status-indicator" :class="{ online: cam.status === 'online', offline: cam.status === 'offline' }">
            <span class="status-dot"></span>
            {{ cam.status === 'online' ? '在线' : '离线' }}
          </div>
        </div>
        <div class="camera-url">{{ cam.rtsp_url }}</div>
        <div class="camera-meta">
          <span>编码: {{ cam.codec || 'H264' }}</span>
          <span>AI: {{ cam.ai_strategy === 'track' ? '检测+跟踪' : cam.ai_strategy === 'detect' ? '仅检测' : '关闭' }}</span>
        </div>
        <div class="card-actions">
          <el-button
            :type="cam.status === 'online' ? 'danger' : 'success'"
            size="small"
            @click="toggleCamera(cam)"
          >
            {{ cam.status === 'online' ? '停止' : '启动' }}
          </el-button>
          <el-button size="small" @click="editCamera(cam)">编辑</el-button>
          <el-button size="small" type="danger" plain @click="deleteCamera(cam.id)">删除</el-button>
        </div>
      </div>

      <div v-if="filteredCameras.length === 0" class="empty-state">
        暂无摄像头，点击「添加摄像头」开始
      </div>
    </div>

    <!-- Add/Edit Dialog -->
    <el-dialog
      v-model="showAddDialog"
      :title="editingCam ? '编辑摄像头' : '添加摄像头'"
      width="480px"
      class="dark-dialog"
    >
      <el-form :model="camForm" label-width="100px" label-position="left">
        <el-form-item label="名称">
          <el-input v-model="camForm.name" placeholder="摄像头名称" />
        </el-form-item>
        <el-form-item label="RTSP地址">
          <el-input v-model="camForm.rtsp_url" placeholder="rtsp://..." />
        </el-form-item>
        <el-form-item label="编码格式">
          <el-select v-model="camForm.codec">
            <el-option label="H264" value="h264" />
            <el-option label="H265" value="h265" />
          </el-select>
        </el-form-item>
        <el-form-item label="AI策略">
          <el-select v-model="camForm.ai_strategy">
            <el-option label="仅检测" value="detect" />
            <el-option label="检测+跟踪" value="track" />
            <el-option label="关闭" value="off" />
          </el-select>
        </el-form-item>
        <el-form-item label="检测间隔(s)">
          <el-input-number v-model="camForm.detect_interval" :min="1" :max="30" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" @click="saveCamera">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { Plus } from '@element-plus/icons-vue'
import { useCameraStore, type Camera } from '../stores/camera'

const store = useCameraStore()
const searchText = ref('')
const statusFilter = ref('all')
const showAddDialog = ref(false)
const editingCam = ref<Camera | null>(null)

const camForm = ref({
  name: '',
  rtsp_url: '',
  codec: 'h264',
  ai_strategy: 'detect',
  detect_interval: 1,
})

const filteredCameras = computed(() => {
  return store.cameras.filter(c => {
    const matchSearch = !searchText.value || c.name.includes(searchText.value)
    const matchStatus = statusFilter.value === 'all' ||
      (statusFilter.value === 'online' && c.status === 'online') ||
      (statusFilter.value === 'offline' && c.status === 'offline')
    return matchSearch && matchStatus
  })
})

async function toggleCamera(cam: Camera) {
  try { await store.toggleStatus(cam.id) } catch (_) { /* fallback */ cam.status = cam.status === 'online' ? 'offline' : 'online' }
}

function editCamera(cam: Camera) {
  editingCam.value = cam
  camForm.value = { ...cam }
  showAddDialog.value = true
}

async function saveCamera() {
  try {
    if (editingCam.value) {
      await store.update(editingCam.value.id, camForm.value)
    } else {
      await store.add(camForm.value)
    }
  } catch (_) {
    // Fallback: if API unavailable, operate on local state
    if (editingCam.value) {
      Object.assign(editingCam.value, camForm.value)
    }
  }
  showAddDialog.value = false
  editingCam.value = null
  camForm.value = { name: '', rtsp_url: '', codec: 'h264', ai_strategy: 'detect', detect_interval: 1 }
}

async function deleteCamera(id: number) {
  try { await store.remove(id) } catch (_) { /* fallback handled by store */ }
}

onMounted(() => { store.fetchAll() })
</script>

<style lang="scss" scoped>
.cameras-page {
  height: 100%;
  overflow-y: auto;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.page-title {
  font-size: var(--font-size-xl);
  color: var(--text-primary);
}

.header-actions {
  display: flex;
  gap: 10px;
  align-items: center;
}

.search-input {
  width: 200px;
}

.status-select {
  width: 120px;
}

.camera-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
  gap: 16px;
}

.camera-card {
  padding: 16px;
}

.card-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.camera-name {
  font-size: var(--font-size-lg);
  color: var(--text-primary);
  font-weight: bold;
}

.status-indicator {
  font-size: var(--font-size-sm);
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 2px 10px;
  border-radius: 12px;
  background: rgba(0, 0, 0, 0.3);

  .status-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
  }

  &.online {
    color: var(--accent-green);
    .status-dot { background: var(--accent-green); box-shadow: 0 0 6px var(--accent-green); }
  }
  &.offline {
    color: var(--accent-red);
    .status-dot { background: var(--accent-red); }
  }
}

.camera-url {
  font-size: var(--font-size-sm);
  color: var(--text-secondary);
  word-break: break-all;
  margin-bottom: 8px;
  padding: 6px 8px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 4px;
  font-family: monospace;
}

.camera-meta {
  display: flex;
  gap: 16px;
  font-size: var(--font-size-sm);
  color: var(--text-secondary);
  margin-bottom: 12px;
}

.card-actions {
  display: flex;
  gap: 8px;
}

.empty-state {
  grid-column: 1 / -1;
  text-align: center;
  color: var(--text-secondary);
  padding: 60px 0;
}
</style>
