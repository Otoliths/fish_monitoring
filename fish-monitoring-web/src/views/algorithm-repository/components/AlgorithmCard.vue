<template>
  <div class="algo-card panel-card glow-border" :class="{ inactive: algo.status !== 'active' }">
    <div class="card-header">
      <div class="algo-icon" :class="algo.status">
        <el-icon :size="20"><Cpu /></el-icon>
      </div>
      <div class="algo-identity">
        <div class="algo-name">{{ algo.displayName }}</div>
        <div class="algo-meta">
          <span class="ver">v{{ algo.version }}</span>
          <span class="framework-tag">{{ algo.framework }}</span>
          <span class="format-tag">{{ algo.modelFormat }}</span>
        </div>
      </div>
      <el-tag
        :type="statusTagType(algo.status)"
        size="small"
        effect="dark"
      >
        {{ statusLabel(algo.status) }}
      </el-tag>
    </div>

    <div class="card-body">
      <div class="algo-category">
        <el-icon :size="14"><FolderOpened /></el-icon>
        <span>{{ algo.category }}</span>
      </div>
      <div class="algo-desc">{{ algo.description }}</div>
      <div class="algo-labels" v-if="algo.labels && algo.labels.length > 0">
        <span v-for="l in algo.labels.slice(0, 5)" :key="l" class="label-chip">{{ l }}</span>
        <span v-if="algo.labels.length > 5" class="label-more">+{{ algo.labels.length - 5 }}</span>
      </div>
    </div>

    <div class="card-footer">
      <div class="footer-stat">
        <el-icon :size="14"><Connection /></el-icon>
        <span>{{ algo.bindCount > 0 ? `已绑定 ${algo.bindCount} 个数据源` : '未绑定' }}</span>
      </div>
      <div class="footer-actions">
        <el-button link type="primary" size="small" @click="$emit('detail', algo)">详情</el-button>
        <el-popconfirm title="确定删除该算法？" @confirm="$emit('remove', algo.id)">
          <template #reference>
            <el-button link type="danger" size="small">删除</el-button>
          </template>
        </el-popconfirm>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Cpu, FolderOpened, Connection } from '@element-plus/icons-vue'
import type { AlgorithmMeta, AlgorithmStatus } from '../../../types/algorithm'
import { ALGORITHM_STATUS_LABELS } from '../../../types/algorithm'

defineProps<{ algo: AlgorithmMeta }>()
defineEmits<{
  detail: [algo: AlgorithmMeta]
  remove: [id: string]
}>()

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
</script>

<style lang="scss" scoped>
.algo-card {
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  transition: all 0.25s;

  &:hover {
    border-color: var(--accent-cyan);
    box-shadow: 0 0 16px rgba(0, 150, 255, 0.15);
  }

  &.inactive { opacity: 0.6; }
}

.card-header {
  display: flex;
  align-items: flex-start;
  gap: 12px;
}

.algo-icon {
  width: 40px;
  height: 40px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  background: rgba(0, 150, 255, 0.15);
  color: var(--accent-cyan);
  &.active { background: rgba(0, 255, 136, 0.12); color: var(--accent-green); }
  &.importing { background: rgba(255, 170, 0, 0.12); color: var(--accent-yellow); }
  &.error { background: rgba(255, 68, 85, 0.12); color: var(--accent-red); }
}

.algo-identity { flex: 1; min-width: 0; }

.algo-name {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.algo-meta {
  display: flex;
  gap: 6px;
  margin-top: 4px;
  .ver { font-size: 11px; color: var(--text-secondary); font-family: 'JetBrains Mono', monospace; }
  .framework-tag {
    font-size: 10px;
    padding: 0 5px;
    border-radius: 3px;
    background: rgba(0, 212, 255, 0.15);
    color: var(--accent-cyan);
  }
  .format-tag {
    font-size: 10px;
    padding: 0 5px;
    border-radius: 3px;
    background: rgba(0, 150, 255, 0.1);
    color: var(--text-secondary);
    font-family: 'JetBrains Mono', monospace;
  }
}

.card-body {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.algo-category {
  font-size: 12px;
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  gap: 4px;
}

.algo-desc {
  font-size: 12px;
  color: var(--text-secondary);
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.algo-labels {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.label-chip {
  font-size: 10px;
  padding: 1px 6px;
  border-radius: 3px;
  background: rgba(0, 150, 255, 0.12);
  color: var(--accent-blue);
}

.label-more {
  font-size: 10px;
  color: var(--text-secondary);
}

.card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 10px;
  border-top: 1px solid rgba(0, 150, 255, 0.1);
}

.footer-stat {
  font-size: 12px;
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  gap: 4px;
}

.footer-actions {
  display: flex;
  gap: 4px;
}
</style>
