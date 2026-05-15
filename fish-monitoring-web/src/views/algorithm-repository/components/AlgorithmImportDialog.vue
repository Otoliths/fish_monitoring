<template>
  <el-dialog
    :model-value="visible"
    @update:model-value="$emit('close')"
    title="导入算法"
    width="580px"
    class="dark-dialog import-dialog"
    :close-on-click-modal="false"
  >
    <!-- Step indicator -->
    <div class="step-indicator">
      <div
        v-for="(s, i) in steps"
        :key="i"
        class="step-dot"
        :class="{ active: currentStep >= i + 1, done: currentStep > i + 1 }"
      >
        <div class="dot-circle">{{ currentStep > i + 1 ? '✓' : i + 1 }}</div>
        <span class="dot-label">{{ s }}</span>
      </div>
    </div>

    <div class="step-body">
      <!-- Step 1: Choose import mode -->
      <div v-if="currentStep === 1" class="step-content">
        <div class="step-title">选择导入方式</div>
        <div class="mode-options">
          <div
            v-for="mode in importModes"
            :key="mode.value"
            class="mode-card glow-border"
            :class="{ selected: form.importMode === mode.value }"
            @click="form.importMode = mode.value"
          >
            <el-icon :size="28"><component :is="mode.icon" /></el-icon>
            <div class="mode-info">
              <div class="mode-name">{{ mode.label }}</div>
              <div class="mode-desc">{{ mode.desc }}</div>
            </div>
            <div class="mode-check" v-if="form.importMode === mode.value">
              <el-icon><SuccessFilled /></el-icon>
            </div>
          </div>
        </div>
      </div>

      <!-- Step 2: Fill algorithm info -->
      <div v-if="currentStep === 2" class="step-content">
        <div class="step-title">填写算法信息</div>
        <el-form label-position="top" size="small" class="import-form">
          <el-row :gutter="12">
            <el-col :span="12">
              <el-form-item label="算法名称 (英文)">
                <el-input v-model="form.name" placeholder="fish-detection-v1" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="显示名称 (中文)">
                <el-input v-model="form.displayName" placeholder="鱼类目标检测 v1" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="算法类别">
            <el-select v-model="form.category" style="width:100%">
              <el-option
                v-for="cat in categories"
                :key="cat"
                :label="cat"
                :value="cat"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="算法描述">
            <el-input v-model="form.description" type="textarea" :rows="2" placeholder="简要描述算法功能和适用场景" />
          </el-form-item>
          <el-row :gutter="12">
            <el-col :span="8">
              <el-form-item label="版本号">
                <el-input v-model="form.version" placeholder="1.0.0" />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="框架类型">
                <el-select v-model="form.framework" style="width:100%">
                  <el-option v-for="fw in frameworks" :key="fw.value" :label="fw.label" :value="fw.value" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="模型格式">
                <el-select v-model="form.modelFormat" style="width:100%">
                  <el-option v-for="mf in modelFormats" :key="mf.value" :label="mf.label" :value="mf.value" />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>
          <!-- Local upload -->
          <el-form-item v-if="form.importMode === 'local'" label="上传算法包">
            <el-upload
              drag
              :auto-upload="false"
              :on-change="handleFileSelect"
              :show-file-list="false"
              accept=".zip"
              class="package-upload"
            >
              <div class="upload-area">
                <el-icon :size="28"><UploadFilled /></el-icon>
                <p>拖拽或点击上传算法包</p>
                <p class="upload-hint">支持 .zip 格式，内含 模型权重文件 和 config.yaml</p>
              </div>
            </el-upload>
          </el-form-item>
          <el-form-item v-if="form.importMode === 'local' && form.file" label="已选文件">
            <span class="file-info">{{ form.file.name }} ({{ formatSize(form.file.size) }})</span>
          </el-form-item>
          <!-- Server path -->
          <el-form-item v-if="form.importMode === 'server'" label="服务器路径">
            <el-input v-model="form.serverPath" placeholder="/data/models/fish-detection-v1/" />
          </el-form-item>
          <!-- Container image -->
          <el-form-item v-if="form.importMode === 'container'" label="镜像地址">
            <el-input v-model="form.imageUrl" placeholder="registry.example.com/fish-detection:v1.0" />
          </el-form-item>
        </el-form>
      </div>

      <!-- Step 3: Validate package -->
      <div v-if="currentStep === 3" class="step-content">
        <div class="step-title">校验算法包</div>
        <div v-if="validating" class="validating-hint">
          <el-icon :size="24" class="spinning"><Loading /></el-icon>
          <p>正在解析并校验算法包结构...</p>
        </div>
        <AlgorithmValidator
          v-else-if="form.validationResult"
          :result="form.validationResult"
          :package-name="form.name || form.file?.name"
        />
        <div v-else class="empty-validate">
          <p>暂无校验结果，请返回上一步上传算法包</p>
        </div>
      </div>

      <!-- Step 4: Confirm import -->
      <div v-if="currentStep === 4" class="step-content">
        <div class="step-title">确认导入</div>
        <div class="summary-card">
          <div class="summary-row" v-for="item in summaryItems" :key="item.label">
            <span class="summary-label">{{ item.label }}</span>
            <span class="summary-value">{{ item.value }}</span>
          </div>
        </div>
        <div class="import-note">
          <el-icon><InfoFilled /></el-icon>
          <span>导入后可在「数据接入」中为新数据源绑定该算法</span>
        </div>
      </div>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="$emit('close')">取消</el-button>
        <el-button v-if="currentStep > 1" @click="currentStep--">上一步</el-button>
        <el-button
          v-if="currentStep < 4"
          type="primary"
          @click="nextStep"
          :disabled="!canProceed"
        >
          下一步
        </el-button>
        <el-button
          v-if="currentStep === 4"
          type="primary"
          :loading="importing"
          @click="handleImport"
        >
          确认导入
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import {
  UploadFilled, FolderOpened, Monitor, SuccessFilled,
  Loading, InfoFilled,
} from '@element-plus/icons-vue'
import { createDefaultImportForm, ALGORITHM_CATEGORIES, FRAMEWORK_LABELS, MODEL_FORMAT_LABELS } from '../../../types/algorithm'
import type { AlgorithmImportForm, AlgorithmFramework, ModelFormat, AlgorithmValidationResult } from '../../../types/algorithm'
import { useAlgorithmService } from '../../../services/algorithmService'
import AlgorithmValidator from './AlgorithmValidator.vue'

const props = defineProps<{ visible: boolean }>()
const emit = defineEmits<{
  close: []
  imported: []
}>()

const service = useAlgorithmService()

const steps = ['选择方式', '填写信息', '校验包', '确认导入']
const currentStep = ref(1)
const form = ref(createDefaultImportForm())
const validating = ref(false)
const importing = ref(false)

const categories = ALGORITHM_CATEGORIES
const frameworks = Object.entries(FRAMEWORK_LABELS).map(([value, label]) => ({ value, label }))
const modelFormats = Object.entries(MODEL_FORMAT_LABELS).map(([value, label]) => ({ value, label }))

const importModes = [
  { value: 'local' as const, label: '本地上传', desc: '上传 .zip 算法包（模型权重 + config.yaml）', icon: UploadFilled },
  { value: 'server' as const, label: '服务器路径', desc: '从服务器文件路径导入', icon: FolderOpened },
  { value: 'container' as const, label: '镜像/容器', desc: '从 Docker 镜像导入', icon: Monitor },
]

const canProceed = computed(() => {
  if (currentStep.value === 1) return true
  if (currentStep.value === 2) {
    return form.value.name.trim() !== '' && form.value.displayName.trim() !== ''
  }
  if (currentStep.value === 3) return true
  return true
})

const summaryItems = computed(() => [
  { label: '算法名称', value: form.value.name },
  { label: '显示名称', value: form.value.displayName },
  { label: '版本', value: form.value.version },
  { label: '类别', value: form.value.category },
  { label: '框架', value: FRAMEWORK_LABELS[form.value.framework] },
  { label: '模型格式', value: form.value.modelFormat },
  { label: '导入方式', value: importModes.find(m => m.value === form.value.importMode)?.label || '--' },
  { label: '文件', value: form.value.file ? `${form.value.file.name} (${formatSize(form.value.file.size)})` : form.value.serverPath || form.value.imageUrl || '--' },
])

function formatSize(bytes: number): string {
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / 1024 / 1024).toFixed(2) + ' MB'
}

function handleFileSelect(file: any) {
  form.value.file = file.raw
}

async function nextStep() {
  if (currentStep.value === 2) {
    // Validate if local upload mode with a file
    if (form.value.importMode === 'local' && form.value.file) {
      currentStep.value = 3
      validating.value = true
      try {
        form.value.validationResult = await service.validatePackage(form.value.file)
      } catch {
        form.value.validationResult = mockFailResult()
      } finally {
        validating.value = false
      }
      return
    }
    // For server/container mode, generate a mock validation
    if (form.value.importMode !== 'local') {
      currentStep.value = 3
      form.value.validationResult = {
        valid: true,
        errors: [],
        warnings: [{ path: 'package', message: '服务器路径模式跳过文件校验，请确认路径正确', severity: 'warning' }],
        files: [],
      }
      return
    }
  }
  currentStep.value++
}

async function handleImport() {
  importing.value = true
  try {
    await service.importAlgorithm(form.value)
    ElMessage.success('算法导入成功')
    emit('imported')
    // Reset
    currentStep.value = 1
    form.value = createDefaultImportForm()
  } catch {
    ElMessage.error('导入失败')
  } finally {
    importing.value = false
  }
}

function mockFailResult(): AlgorithmValidationResult {
  return {
    valid: false,
    errors: [{ path: 'model.*', message: '无法解析算法包结构，请确认文件格式正确', severity: 'error' }],
    warnings: [],
    files: [],
  }
}
</script>

<style lang="scss" scoped>
.step-indicator {
  display: flex;
  justify-content: center;
  gap: 40px;
  padding: 0 0 20px 0;
  border-bottom: 1px solid rgba(0, 150, 255, 0.12);
  margin-bottom: 20px;
}

.step-dot {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  position: relative;

  & + &::before {
    content: '';
    position: absolute;
    top: 14px;
    right: 100%;
    width: 40px;
    height: 1px;
    background: rgba(0, 150, 255, 0.2);
  }

  .dot-circle {
    width: 28px;
    height: 28px;
    border-radius: 50%;
    border: 2px solid rgba(0, 150, 255, 0.2);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 12px;
    font-weight: 600;
    color: var(--text-secondary);
    transition: all 0.3s;
  }

  .dot-label {
    font-size: 11px;
    color: var(--text-secondary);
    transition: color 0.3s;
  }

  &.active {
    .dot-circle {
      border-color: var(--accent-cyan);
      color: var(--accent-cyan);
      box-shadow: 0 0 8px rgba(0, 212, 255, 0.3);
    }
    .dot-label { color: var(--accent-cyan); }
  }

  &.done {
    .dot-circle {
      background: var(--accent-green);
      border-color: var(--accent-green);
      color: #000;
    }
    .dot-label { color: var(--accent-green); }
  }
}

.step-content {
  min-height: 260px;
}

.step-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 16px;
}

.mode-options {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.mode-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 16px;
  cursor: pointer;
  transition: all 0.2s;

  &:hover { border-color: var(--accent-cyan); }
  &.selected {
    border-color: var(--accent-cyan);
    background: rgba(0, 212, 255, 0.06);
    box-shadow: 0 0 12px rgba(0, 150, 255, 0.15);
  }

  .mode-info { flex: 1; }
  .mode-name { font-size: 14px; color: var(--text-primary); font-weight: 500; }
  .mode-desc { font-size: 12px; color: var(--text-secondary); margin-top: 2px; }
  .mode-check { color: var(--accent-green); }
}

.validating-hint {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 0;
  color: var(--text-secondary);
  gap: 12px;
  p { font-size: 13px; }
}

.spinning { animation: spin 1.2s linear infinite; }

.empty-validate {
  text-align: center;
  padding: 40px 0;
  color: var(--text-secondary);
}

.summary-card {
  background: rgba(0, 0, 0, 0.2);
  border: 1px solid rgba(0, 150, 255, 0.15);
  border-radius: 6px;
  overflow: hidden;
}

.summary-row {
  display: flex;
  padding: 10px 14px;
  border-bottom: 1px solid rgba(0, 150, 255, 0.06);
  &:last-child { border-bottom: none; }
  .summary-label {
    width: 100px;
    flex-shrink: 0;
    font-size: 13px;
    color: var(--text-secondary);
  }
  .summary-value {
    font-size: 13px;
    color: var(--text-primary);
    font-family: 'JetBrains Mono', monospace;
    word-break: break-all;
  }
}

.import-note {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 14px;
  padding: 10px 12px;
  background: rgba(0, 150, 255, 0.08);
  border-radius: 6px;
  color: var(--accent-blue);
  font-size: 12px;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

.upload-area {
  padding: 16px 0;
  text-align: center;
  color: var(--text-secondary);
  p { margin: 4px 0; font-size: 13px; }
  .upload-hint { font-size: 11px !important; color: var(--text-tertiary, #556) !important; }
}

.file-info { font-size: 13px; color: var(--accent-green); font-family: 'JetBrains Mono', monospace; }

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
</style>
