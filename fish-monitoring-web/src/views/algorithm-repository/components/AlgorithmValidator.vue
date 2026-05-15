<template>
  <div class="validator">
    <!-- Package file tree -->
    <div class="file-tree">
      <div class="tree-title">
        <el-icon><FolderOpened /></el-icon>
        <span>{{ packageName }}</span>
      </div>
      <div class="tree-files">
        <div
          v-for="file in result.files"
          :key="file.name"
          class="tree-file"
          :class="file.status"
        >
          <el-icon :size="14">
            <SuccessFilled v-if="file.status === 'ok'" />
            <WarningFilled v-else-if="file.status === 'missing'" />
            <CircleCloseFilled v-else />
          </el-icon>
          <span class="file-name">{{ file.name }}</span>
          <span class="file-size" v-if="file.size > 0">{{ formatSize(file.size) }}</span>
          <span class="file-status" v-else>
            {{ file.status === 'missing' ? '缺失' : '无效' }}
          </span>
        </div>
      </div>
    </div>

    <!-- Validation messages -->
    <div class="validation-messages">
      <div v-if="result.errors.length > 0" class="msg-group errors">
        <div class="msg-title">
          <el-icon><CircleCloseFilled /></el-icon>
          <span>{{ result.errors.length }} 个错误</span>
        </div>
        <div v-for="e in result.errors" :key="e.path" class="msg-item error">
          <span class="msg-path">{{ e.path }}</span>
          <span class="msg-text">{{ e.message }}</span>
        </div>
      </div>

      <div v-if="result.warnings.length > 0" class="msg-group warnings">
        <div class="msg-title">
          <el-icon><WarningFilled /></el-icon>
          <span>{{ result.warnings.length }} 个警告</span>
        </div>
        <div v-for="w in result.warnings" :key="w.path" class="msg-item warning">
          <span class="msg-path">{{ w.path }}</span>
          <span class="msg-text">{{ w.message }}</span>
        </div>
      </div>

      <div v-if="result.valid && result.errors.length === 0" class="msg-group success">
        <div class="msg-title">
          <el-icon><SuccessFilled /></el-icon>
          <span>校验通过</span>
        </div>
        <div class="msg-item success">
          算法包结构完整，可导入至算法仓库
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { FolderOpened, SuccessFilled, WarningFilled, CircleCloseFilled } from '@element-plus/icons-vue'
import type { AlgorithmValidationResult } from '../../../types/algorithm'

const props = defineProps<{
  result: AlgorithmValidationResult
  packageName?: string
}>()

const packageName = computed(() => props.packageName || 'algorithm_package')

function formatSize(bytes: number): string {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / 1024 / 1024).toFixed(2) + ' MB'
}
</script>

<style lang="scss" scoped>
.validator {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.file-tree {
  background: rgba(0, 0, 0, 0.25);
  border: 1px solid rgba(0, 150, 255, 0.15);
  border-radius: 6px;
  padding: 12px;
}

.tree-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--accent-cyan);
  margin-bottom: 10px;
  padding-bottom: 8px;
  border-bottom: 1px solid rgba(0, 150, 255, 0.1);
}

.tree-files {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.tree-file {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 8px;
  border-radius: 3px;
  font-size: 12px;
  font-family: 'JetBrains Mono', monospace;

  .file-name { flex: 1; color: var(--text-primary); }
  .file-size { color: var(--text-secondary); font-size: 11px; }
  .file-status { color: var(--accent-red); font-size: 11px; }

  &.ok {
    color: var(--accent-green);
    &:hover { background: rgba(0, 255, 136, 0.05); }
  }
  &.missing {
    color: var(--accent-yellow);
    .file-name { color: var(--text-secondary); }
    &:hover { background: rgba(255, 170, 0, 0.05); }
  }
  &.invalid {
    color: var(--accent-red);
    &:hover { background: rgba(255, 68, 85, 0.05); }
  }
}

.validation-messages {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.msg-group {
  padding: 10px 12px;
  border-radius: 6px;
  &.errors { background: rgba(255, 68, 85, 0.08); border: 1px solid rgba(255, 68, 85, 0.2); }
  &.warnings { background: rgba(255, 170, 0, 0.08); border: 1px solid rgba(255, 170, 0, 0.2); }
  &.success { background: rgba(0, 255, 136, 0.06); border: 1px solid rgba(0, 255, 136, 0.2); }
}

.msg-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 6px;
  .msg-group.errors & { color: var(--accent-red); }
  .msg-group.warnings & { color: var(--accent-yellow); }
  .msg-group.success & { color: var(--accent-green); }
}

.msg-item {
  font-size: 12px;
  padding: 3px 0 3px 20px;
  color: var(--text-secondary);
  &.success { color: var(--accent-green); padding-left: 0; }
  .msg-path {
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    margin-right: 8px;
    &.error .msg-group.errors & { color: var(--accent-red); }
  }
}
</style>
