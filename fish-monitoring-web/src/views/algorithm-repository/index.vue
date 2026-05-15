<template>
  <div class="repo-page">
    <div class="page-header">
      <h2 class="page-title">算法仓库</h2>
      <el-button type="primary" size="small" @click="showImport = true">
        <el-icon><Plus /></el-icon> 导入算法
      </el-button>
    </div>

    <!-- Filter bar -->
    <div class="filter-bar">
      <div class="filter-left">
        <el-select v-model="categoryFilter" size="small" class="filter-select">
          <el-option label="全部分类" value="" />
          <el-option v-for="cat in categories" :key="cat" :label="cat" :value="cat" />
        </el-select>
        <el-select v-model="frameworkFilter" size="small" class="filter-select">
          <el-option label="全部框架" value="" />
          <el-option
            v-for="fw in frameworks"
            :key="fw.value"
            :label="fw.label"
            :value="fw.value"
          />
        </el-select>
        <el-select v-model="statusFilter" size="small" class="filter-select">
          <el-option label="全部状态" value="" />
          <el-option label="已激活" value="active" />
          <el-option label="未激活" value="inactive" />
          <el-option label="导入中" value="importing" />
          <el-option label="异常" value="error" />
        </el-select>
      </div>
      <div class="filter-right">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索算法..."
          size="small"
          class="search-input"
          clearable
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <span class="total-hint">共 {{ filteredAlgos.length }} / {{ store.algorithms.length }} 个</span>
      </div>
    </div>

    <!-- Algorithm card grid -->
    <div class="card-grid" v-loading="store.loading" element-loading-text="加载算法列表..." element-loading-background="rgba(10,22,40,0.7)">
      <AlgorithmCard
        v-for="algo in filteredAlgos"
        :key="algo.id"
        :algo="algo"
        @detail="showDetail = true; detailAlgo = algo"
        @remove="handleRemove"
      />

      <!-- Empty state -->
      <div v-if="!store.loading && filteredAlgos.length === 0" class="empty-state">
        <el-icon :size="48"><FolderOpened /></el-icon>
        <p class="empty-title">暂无算法</p>
        <p class="empty-desc">点击「导入算法」添加第一个算法模型</p>
        <el-button type="primary" size="small" @click="showImport = true">
          <el-icon><Plus /></el-icon> 导入算法
        </el-button>
      </div>
    </div>

    <!-- Import Dialog -->
    <AlgorithmImportDialog
      :visible="showImport"
      @close="showImport = false"
      @imported="onImported"
    />

    <!-- Detail Dialog -->
    <el-dialog
      v-model="showDetail"
      title="算法详情"
      width="500px"
      class="dark-dialog"
    >
      <template v-if="detailAlgo">
        <div class="detail-grid">
          <div class="d-item">
            <span class="d-label">名称</span>
            <span class="d-value">{{ detailAlgo.name }}</span>
          </div>
          <div class="d-item">
            <span class="d-label">显示名称</span>
            <span class="d-value">{{ detailAlgo.displayName }}</span>
          </div>
          <div class="d-item">
            <span class="d-label">版本</span>
            <span class="d-value mono">v{{ detailAlgo.version }}</span>
          </div>
          <div class="d-item">
            <span class="d-label">分类</span>
            <span class="d-value">{{ detailAlgo.category }}</span>
          </div>
          <div class="d-item">
            <span class="d-label">框架</span>
            <span class="d-value">{{ detailAlgo.framework }}</span>
          </div>
          <div class="d-item">
            <span class="d-label">模型格式</span>
            <span class="d-value mono">{{ detailAlgo.modelFormat }}</span>
          </div>
          <div class="d-item">
            <span class="d-label">输出类型</span>
            <span class="d-value">{{ detailAlgo.outputType }}</span>
          </div>
          <div class="d-item">
            <span class="d-label">默认频率</span>
            <span class="d-value">{{ detailAlgo.defaultFrequency }}s</span>
          </div>
          <div class="d-item">
            <span class="d-label">状态</span>
            <span class="d-value">
              <el-tag :type="statusTagType(detailAlgo.status)" size="small" effect="dark">
                {{ statusLabel(detailAlgo.status) }}
              </el-tag>
            </span>
          </div>
          <div class="d-item">
            <span class="d-label">绑定数据源</span>
            <span class="d-value">{{ detailAlgo.bindCount }} 个</span>
          </div>
          <div class="d-item">
            <span class="d-label">包路径</span>
            <span class="d-value mono">{{ detailAlgo.packagePath }}</span>
          </div>
          <div class="d-item" v-if="detailAlgo.packageSize > 0">
            <span class="d-label">包大小</span>
            <span class="d-value">{{ formatSize(detailAlgo.packageSize) }}</span>
          </div>
        </div>
        <div v-if="detailAlgo.labels && detailAlgo.labels.length > 0" class="detail-labels">
          <div class="d-label" style="margin-bottom:6px">标签列表({{ detailAlgo.labels.length }})</div>
          <div class="labels-wrap">
            <span v-for="l in detailAlgo.labels" :key="l" class="label-chip">{{ l }}</span>
          </div>
        </div>
        <div v-if="detailAlgo.defaultParams && Object.keys(detailAlgo.defaultParams).length > 0" class="detail-params">
          <div class="d-label" style="margin-bottom:6px">默认参数</div>
          <div class="params-grid">
            <div v-for="(v, k) in detailAlgo.defaultParams" :key="k" class="param-item">
              <span class="param-key">{{ k }}</span>
              <span class="param-val">{{ v }}</span>
            </div>
          </div>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus, Search, FolderOpened } from '@element-plus/icons-vue'
import {
  ALGORITHM_CATEGORIES, FRAMEWORK_LABELS, ALGORITHM_STATUS_LABELS,
} from '../../types/algorithm'
import type { AlgorithmMeta, AlgorithmStatus } from '../../types/algorithm'
import { useAlgorithmStore } from '../../stores/algorithm'
import AlgorithmCard from './components/AlgorithmCard.vue'
import AlgorithmImportDialog from './components/AlgorithmImportDialog.vue'

const store = useAlgorithmStore()

const showImport = ref(false)
const showDetail = ref(false)
const detailAlgo = ref<AlgorithmMeta | null>(null)

const categoryFilter = ref('')
const frameworkFilter = ref('')
const statusFilter = ref('')
const searchKeyword = ref('')

const categories = ALGORITHM_CATEGORIES
const frameworks = Object.entries(FRAMEWORK_LABELS).map(([value, label]) => ({ value, label }))

const statusLabel = (s: AlgorithmStatus) => ALGORITHM_STATUS_LABELS[s]
const statusTagType = (s: AlgorithmStatus) => {
  switch (s) {
    case 'active': return 'success'
    case 'inactive': return 'info'
    case 'importing': return 'warning'
    case 'error': return 'danger'
    default: return 'info'
  }
}

const filteredAlgos = computed(() => {
  return store.algorithms.filter(a => {
    if (categoryFilter.value && a.category !== categoryFilter.value) return false
    if (frameworkFilter.value && a.framework !== frameworkFilter.value) return false
    if (statusFilter.value && a.status !== statusFilter.value) return false
    if (searchKeyword.value) {
      const kw = searchKeyword.value.toLowerCase()
      if (!a.name.toLowerCase().includes(kw) && !a.displayName.includes(kw) && !a.description.includes(kw)) return false
    }
    return true
  })
})

function formatSize(bytes: number): string {
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / 1024 / 1024).toFixed(2) + ' MB'
}

async function handleRemove(id: string) {
  const ok = await store.remove(id)
  if (ok) ElMessage.success('已删除')
}

function onImported() {
  showImport.value = false
  store.fetchAll()
}

onMounted(() => { store.fetchAll() })
</script>

<style lang="scss" scoped>
.repo-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  flex-shrink: 0;
}

.page-title {
  font-size: 18px;
  color: var(--accent-cyan);
  font-weight: 600;
  margin: 0;
}

// Filter bar
.filter-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  flex-shrink: 0;
  gap: 12px;
}

.filter-left, .filter-right {
  display: flex;
  gap: 8px;
  align-items: center;
}

.filter-select { width: 130px; }
.search-input { width: 200px; }
.total-hint { font-size: 12px; color: var(--text-secondary); white-space: nowrap; }

// Card grid
.card-grid {
  flex: 1;
  overflow-y: auto;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 16px;
  align-content: flex-start;
  padding: 2px;
}

// Empty
.empty-state {
  grid-column: 1 / -1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 80px 0;
  color: var(--text-secondary);
  gap: 8px;
  .empty-title { font-size: 16px; color: var(--text-secondary); margin: 0; }
  .empty-desc { font-size: 13px; color: var(--text-tertiary, #556); margin: 0 0 12px; }
}

// Detail
.detail-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.d-item {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.d-label {
  font-size: 12px;
  color: var(--text-secondary);
}

.d-value {
  font-size: 13px;
  color: var(--text-primary);
  font-family: 'JetBrains Mono', monospace;
}

.mono { font-family: 'JetBrains Mono', monospace; }

.detail-labels {
  margin-top: 16px;
  padding-top: 12px;
  border-top: 1px solid rgba(0, 150, 255, 0.1);
}

.labels-wrap {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.label-chip {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 3px;
  background: rgba(0, 150, 255, 0.12);
  color: var(--accent-blue);
}

.detail-params {
  margin-top: 16px;
  padding-top: 12px;
  border-top: 1px solid rgba(0, 150, 255, 0.1);
}

.params-grid {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.param-item {
  display: flex;
  gap: 12px;
  font-size: 12px;
  .param-key { color: var(--text-secondary); min-width: 120px; }
  .param-val { color: var(--accent-cyan); font-family: 'JetBrains Mono', monospace; }
}
</style>
