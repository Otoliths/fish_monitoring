<template>
  <div class="algorithm-page">
    <h2 class="page-title">算法管理</h2>

    <!-- Row 1: Active Model Info + Weight Management -->
    <div class="top-row">
      <div class="panel-card glow-border model-info-card">
        <div class="panel-title">当前模型</div>
        <div class="info-grid">
          <div class="info-item">
            <span class="info-label">权重文件</span>
            <span class="info-value">{{ config?.model?.engine_path || '--' }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">输入尺寸</span>
            <span class="info-value">{{ config?.model?.input_width }} × {{ config?.model?.input_height }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">推理精度</span>
            <span class="info-value">{{ config?.inference?.fp16 ? 'FP16' : 'FP32' }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">最大批处理</span>
            <span class="info-value">{{ config?.inference?.max_batch_size }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">物种列表</span>
            <span class="info-value species-tags">
              <span v-for="s in config?.model?.species_names" :key="s" class="species-tag">{{ s }}</span>
            </span>
          </div>
        </div>
      </div>

      <div class="panel-card glow-border weight-card">
        <div class="panel-title">
          权重文件
          <span class="title-hint">({{ weights.length }} 个文件)</span>
        </div>
        <el-upload
          drag
          :auto-upload="false"
          :on-change="handleUpload"
          :show-file-list="false"
          accept=".pt,.onnx,.engine,.pth,.bin,.weights"
          class="weight-upload"
        >
          <div class="upload-area">
            <el-icon :size="28" class="upload-icon"><UploadFilled /></el-icon>
            <p>拖拽或点击上传权重文件</p>
            <p class="upload-hint">支持 .pt .onnx .engine .pth .bin .weights</p>
          </div>
        </el-upload>
        <div class="weight-list" v-if="weights.length > 0">
          <div
            v-for="w in weights"
            :key="w.name"
            class="weight-item"
            :class="{ active: w.active }"
          >
            <div class="weight-info">
              <span class="weight-name">{{ w.name }}</span>
              <span class="weight-meta">{{ w.size_mb }} MB · {{ w.modified }}</span>
            </div>
            <div class="weight-actions">
              <el-tag v-if="w.active" type="success" size="small" effect="dark">使用中</el-tag>
              <el-button
                v-else
                type="primary"
                size="small"
                :loading="activating === w.name"
                @click="handleActivate(w.name)"
              >
                激活
              </el-button>
              <el-button
                type="danger"
                size="small"
                :disabled="w.active"
                :loading="deleting === w.name"
                @click="handleDelete(w.name)"
              >
                删除
              </el-button>
            </div>
          </div>
        </div>
        <div v-else class="empty-hint">暂无权重文件，请上传</div>
      </div>
    </div>

    <!-- Row 2: Inference Parameters -->
    <div class="panel-card glow-border params-card">
      <div class="panel-title">推理参数</div>
      <div class="params-grid">
        <div class="param-item">
          <label>置信度阈值 <span class="param-val">{{ form.confidence_threshold }}</span></label>
          <el-slider
            v-model="form.confidence_threshold"
            :min="0.05"
            :max="0.95"
            :step="0.05"
            :marks="{ 0.05: '0.05', 0.25: '0.25', 0.5: '0.5', 0.75: '0.75', 0.95: '0.95' }"
            show-input
          />
        </div>
        <div class="param-item">
          <label>NMS IoU 阈值 <span class="param-val">{{ form.nms_iou_threshold }}</span></label>
          <el-slider
            v-model="form.nms_iou_threshold"
            :min="0.1"
            :max="0.9"
            :step="0.05"
            :marks="{ 0.1: '0.1', 0.3: '0.3', 0.5: '0.5', 0.7: '0.7', 0.9: '0.9' }"
            show-input
          />
        </div>
        <div class="param-item">
          <label>像素/厘米比 <span class="param-val">{{ form.pixel_per_cm }}</span></label>
          <el-slider
            v-model="form.pixel_per_cm"
            :min="5"
            :max="30"
            :step="0.5"
            :marks="{ 5: '5', 12: '12', 20: '20', 30: '30' }"
            show-input
          />
        </div>
        <div class="param-item">
          <label>追踪高阈值 <span class="param-val">{{ form.track_high_thresh }}</span></label>
          <el-slider
            v-model="form.track_high_thresh"
            :min="0.1"
            :max="0.9"
            :step="0.05"
            show-input
          />
        </div>
        <div class="param-item">
          <label>追踪低阈值 <span class="param-val">{{ form.track_low_thresh }}</span></label>
          <el-slider
            v-model="form.track_low_thresh"
            :min="0.05"
            :max="0.5"
            :step="0.05"
            show-input
          />
        </div>
        <div class="param-item">
          <label>最大丢失帧数 <span class="param-val">{{ form.track_max_time_lost }}</span></label>
          <el-input-number
            v-model="form.track_max_time_lost"
            :min="5"
            :max="120"
            :step="5"
            controls-position="right"
          />
        </div>
      </div>
      <div class="params-actions">
        <el-button type="primary" :loading="saving" @click="handleSave">
          <el-icon><Check /></el-icon> 保存配置
        </el-button>
        <span class="save-hint">参数修改即时生效，保存后写入配置文件</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, reactive } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { UploadFilled, Check } from '@element-plus/icons-vue'

interface ModelConfig {
  engine_path: string
  input_width: number
  input_height: number
  confidence_threshold: number
  nms_iou_threshold: number
  pixel_per_cm: number
  track_high_thresh: number
  track_low_thresh: number
  track_max_time_lost: number
  species_names: string[]
}

interface InferenceConfig {
  fp16: boolean
  max_batch_size: number
}

interface AlgoConfig {
  model: ModelConfig
  inference: InferenceConfig
}

interface WeightItem {
  name: string
  size_mb: number
  modified: string
  active: boolean
}

const config = ref<AlgoConfig | null>(null)
const weights = ref<WeightItem[]>([])
const activating = ref('')
const deleting = ref('')
const saving = ref(false)

const form = reactive({
  confidence_threshold: 0.25,
  nms_iou_threshold: 0.45,
  pixel_per_cm: 12.0,
  track_high_thresh: 0.5,
  track_low_thresh: 0.1,
  track_max_time_lost: 30,
})

function syncForm(cfg: AlgoConfig) {
  form.confidence_threshold = cfg.model.confidence_threshold
  form.nms_iou_threshold = cfg.model.nms_iou_threshold
  form.pixel_per_cm = cfg.model.pixel_per_cm
  form.track_high_thresh = cfg.model.track_high_thresh
  form.track_low_thresh = cfg.model.track_low_thresh
  form.track_max_time_lost = cfg.model.track_max_time_lost
}

async function fetchConfig() {
  try {
    const res = await fetch('/api/algorithm/config')
    if (res.ok) {
      config.value = await res.json()
      syncForm(config.value!)
    }
  } catch { /* ignore */ }
}

async function fetchWeights() {
  try {
    const res = await fetch('/api/algorithm/weights')
    if (res.ok) {
      const data = await res.json()
      weights.value = data.weights || []
    }
  } catch { /* ignore */ }
}

async function handleUpload(file: any) {
  const formData = new FormData()
  formData.append('file', file.raw)
  try {
    const res = await fetch('/api/algorithm/weights/upload', {
      method: 'POST',
      body: formData,
    })
    if (res.ok) {
      ElMessage.success('上传成功')
      fetchWeights()
    } else {
      const err = await res.json()
      ElMessage.error(err.detail || '上传失败')
    }
  } catch {
    ElMessage.error('上传失败')
  }
}

async function handleActivate(name: string) {
  activating.value = name
  try {
    const res = await fetch('/api/algorithm/weights/activate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name }),
    })
    if (res.ok) {
      ElMessage.success('权重已激活，请重启服务使新模型生效')
      fetchWeights()
      fetchConfig()
    } else {
      const err = await res.json()
      ElMessage.error(err.detail || '激活失败')
    }
  } catch {
    ElMessage.error('激活失败')
  } finally {
    activating.value = ''
  }
}

async function handleDelete(name: string) {
  try {
    await ElMessageBox.confirm(`确定删除权重文件「${name}」？`, '确认删除', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  deleting.value = name
  try {
    const res = await fetch(`/api/algorithm/weights/${encodeURIComponent(name)}`, {
      method: 'DELETE',
    })
    if (res.ok) {
      ElMessage.success('已删除')
      fetchWeights()
    } else {
      const err = await res.json()
      ElMessage.error(err.detail || '删除失败')
    }
  } catch {
    ElMessage.error('删除失败')
  } finally {
    deleting.value = ''
  }
}

async function handleSave() {
  saving.value = true
  try {
    const res = await fetch('/api/algorithm/config', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ...form }),
    })
    if (res.ok) {
      const data = await res.json()
      const keys = Object.keys(data.updated || {})
      ElMessage.success(`已保存 ${keys.length} 项参数`)
      fetchConfig()
    } else {
      const err = await res.json()
      ElMessage.error(err.detail || '保存失败')
    }
  } catch {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  fetchConfig()
  fetchWeights()
})
</script>

<style lang="scss" scoped>
.algorithm-page {
  padding: 8px;
  overflow-y: auto;
  flex: 1;
}

.page-title {
  font-size: 18px;
  color: var(--accent-cyan);
  margin: 0 0 16px 0;
  font-weight: 600;
}

.top-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 16px;
}

.panel-card {
  padding: 16px;
  background: var(--bg-card);
  border-radius: 6px;
}

.panel-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--accent-cyan);
  margin-bottom: 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid rgba(0, 150, 255, 0.15);

  .title-hint {
    font-size: 12px;
    font-weight: 400;
    color: var(--text-secondary);
    margin-left: 8px;
  }
}

/* Model Info */
.info-grid {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.info-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
}

.info-label {
  min-width: 80px;
  font-size: 13px;
  color: var(--text-secondary);
  flex-shrink: 0;
}

.info-value {
  font-size: 13px;
  color: var(--text-primary);
  font-family: 'JetBrains Mono', monospace;
}

.species-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.species-tag {
  font-size: 11px;
  background: rgba(0, 150, 255, 0.15);
  color: var(--accent-blue);
  padding: 2px 8px;
  border-radius: 3px;
  font-family: inherit;
}

/* Weight Upload */
.weight-upload {
  margin-bottom: 12px;
}

.upload-area {
  padding: 16px 0;
  text-align: center;
  color: var(--text-secondary);

  p {
    margin: 4px 0;
    font-size: 13px;
  }
}

.upload-icon {
  color: var(--accent-cyan);
  margin-bottom: 4px;
}

.upload-hint {
  font-size: 11px !important;
  color: var(--text-tertiary) !important;
}

.weight-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.weight-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 12px;
  background: rgba(0, 150, 255, 0.05);
  border: 1px solid rgba(0, 150, 255, 0.1);
  border-radius: 4px;
  transition: all 0.2s;

  &.active {
    border-color: rgba(0, 255, 136, 0.3);
    background: rgba(0, 255, 136, 0.05);
  }

  &:hover {
    border-color: rgba(0, 150, 255, 0.25);
  }
}

.weight-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  overflow: hidden;
}

.weight-name {
  font-size: 13px;
  color: var(--text-primary);
  font-family: 'JetBrains Mono', monospace;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.weight-meta {
  font-size: 11px;
  color: var(--text-secondary);
}

.weight-actions {
  display: flex;
  gap: 6px;
  align-items: center;
  flex-shrink: 0;
  margin-left: 12px;
}

.empty-hint {
  text-align: center;
  color: var(--text-secondary);
  font-size: 13px;
  padding: 16px 0;
}

/* Parameters */
.params-card {
  margin-bottom: 16px;
}

.params-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px 32px;
  margin-bottom: 20px;
}

.param-item {
  label {
    display: block;
    font-size: 13px;
    color: var(--text-secondary);
    margin-bottom: 8px;
  }

  .param-val {
    color: var(--accent-cyan);
    font-weight: 600;
    margin-left: 6px;
  }
}

.params-actions {
  display: flex;
  align-items: center;
  gap: 16px;
  padding-top: 12px;
  border-top: 1px solid rgba(0, 150, 255, 0.1);
}

.save-hint {
  font-size: 12px;
  color: var(--text-tertiary);
}
</style>
