<template>
  <div class="system-page">
    <h2 class="page-title">系统监控</h2>

    <!-- Resource Gauges -->
    <div class="gauge-row">
      <div class="gauge-card panel-card glow-border">
        <div class="gauge-label">CPU</div>
        <v-chart :option="cpuGaugeOption" autoresize style="height:160px" />
        <div class="gauge-value">{{ store.stats.cpu_percent }}%</div>
      </div>
      <div class="gauge-card panel-card glow-border">
        <div class="gauge-label">GPU</div>
        <v-chart :option="gpuGaugeOption" autoresize style="height:160px" />
        <div class="gauge-value">{{ store.stats.gpu_percent }}%</div>
      </div>
      <div class="gauge-card panel-card glow-border">
        <div class="gauge-label">内存</div>
        <v-chart :option="memGaugeOption" autoresize style="height:160px" />
        <div class="gauge-value">{{ store.stats.memory_percent }}%</div>
      </div>
      <div class="gauge-card panel-card glow-border">
        <div class="gauge-label">温度</div>
        <v-chart :option="tempGaugeOption" autoresize style="height:160px" />
        <div class="gauge-value">{{ store.stats.gpu_temp }}°C</div>
      </div>
    </div>

    <!-- History Charts -->
    <div class="chart-row">
      <div class="chart-card panel-card glow-border">
        <div class="panel-title">CPU 使用率</div>
        <v-chart :option="cpuChartOption" autoresize style="height:220px" />
      </div>
      <div class="chart-card panel-card glow-border">
        <div class="panel-title">GPU 使用率</div>
        <v-chart :option="gpuChartOption" autoresize style="height:220px" />
      </div>
    </div>

    <div class="chart-row">
      <div class="chart-card panel-card glow-border">
        <div class="panel-title">内存使用</div>
        <v-chart :option="memChartOption" autoresize style="height:200px" />
      </div>
      <div class="chart-card panel-card glow-border">
        <div class="panel-title">磁盘使用</div>
        <v-chart :option="diskChartOption" autoresize style="height:200px" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { GaugeChart, LineChart, BarChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, TitleComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import { useSystemStore } from '../stores/system'

use([GaugeChart, LineChart, BarChart, GridComponent, TooltipComponent, TitleComponent, CanvasRenderer])

const store = useSystemStore()

function gaugeOption(value: number, max: number, color: string) {
  return {
    backgroundColor: 'transparent',
    series: [{
      type: 'gauge',
      startAngle: 210,
      endAngle: -30,
      center: ['50%', '60%'],
      radius: '90%',
      min: 0,
      max,
      splitNumber: 10,
      axisLine: {
        show: true,
        lineStyle: { width: 12, color: [[value / max, color], [1, 'rgba(255,255,255,0.1)']] }
      },
      pointer: { length: '60%', width: 4, itemStyle: { color: '#8899bb' } },
      axisTick: { show: false },
      splitLine: { show: false },
      axisLabel: { show: false },
      detail: { show: false },
      data: [{ value }]
    }]
  }
}

const cpuGaugeOption = computed(() => gaugeOption(store.stats.cpu_percent, 100, '#00d4ff'))
const gpuGaugeOption = computed(() => gaugeOption(store.stats.gpu_percent, 100, '#44ff88'))
const memGaugeOption = computed(() => gaugeOption(store.stats.memory_percent, 100, '#ffaa00'))
const tempGaugeOption = computed(() => gaugeOption(store.stats.gpu_temp, 90, '#ff4455'))

function lineChartOption(data: number[], color: string, unit: string) {
  const labels = data.length > 0 ? data.map((_, i) => `${i * 2}s`) : ['--']
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', formatter: `{c} ${unit}` },
    grid: { top: 10, right: 20, bottom: 20, left: 40 },
    xAxis: {
      type: 'category',
      data: labels,
      axisLabel: { color: '#8899bb', fontSize: 10, interval: 9 },
      axisLine: { lineStyle: { color: 'rgba(255,255,255,0.1)' } }
    },
    yAxis: {
      type: 'value',
      axisLabel: { color: '#8899bb', fontSize: 10 },
      splitLine: { lineStyle: { color: 'rgba(255,255,255,0.05)' } }
    },
    series: [{
      type: 'line',
      data,
      smooth: true,
      symbol: 'none',
      lineStyle: { color, width: 2 },
      areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: color + '40' }, { offset: 1, color: 'transparent' }] } }
    }]
  }
}

const cpuChartOption = computed(() => lineChartOption(store.stats.cpu_history, '#00d4ff', '%'))
const gpuChartOption = computed(() => lineChartOption(store.stats.gpu_history, '#44ff88', '%'))
const memChartOption = computed(() => lineChartOption(store.stats.memory_history, '#ffaa00', '%'))

const diskChartOption = computed(() => ({
  backgroundColor: 'transparent',
  tooltip: { trigger: 'axis' },
  grid: { top: 10, right: 20, bottom: 20, left: 40 },
  xAxis: { type: 'category', data: ['系统', '数据', '日志', '模型', '截图'], axisLabel: { color: '#8899bb', fontSize: 10 } },
  yAxis: { type: 'value', axisLabel: { color: '#8899bb', fontSize: 10, formatter: '{value} GB' }, splitLine: { lineStyle: { color: 'rgba(255,255,255,0.05)' } } },
  series: [
    { name: '已用', type: 'bar', data: [15, 38, 22, 35, 8], itemStyle: { color: '#1890ff', borderRadius: [4, 4, 0, 0] }, barWidth: 20 },
    { name: '可用', type: 'bar', data: [35, 12, 28, 15, 42], itemStyle: { color: 'rgba(255,255,255,0.1)', borderRadius: [4, 4, 0, 0] }, barWidth: 20, barGap: '-100%' },
  ]
}))

onMounted(() => { store.startPolling(2000) })
onUnmounted(() => { store.stopPolling() })
</script>

<style lang="scss" scoped>
.system-page {
  height: 100%;
  overflow-y: auto;
}

.page-title {
  font-size: var(--font-size-xl);
  color: var(--text-primary);
  margin-bottom: 20px;
}

.gauge-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 20px;
}

.gauge-card {
  text-align: center;
  padding: 12px;
}

.gauge-label {
  font-size: var(--font-size-sm);
  color: var(--text-secondary);
  margin-bottom: 4px;
  text-transform: uppercase;
  letter-spacing: 2px;
}

.gauge-value {
  font-size: var(--font-size-xxl);
  font-weight: bold;
  background: linear-gradient(180deg, var(--accent-cyan) 0%, var(--accent-blue) 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  margin-top: -10px;
}

.chart-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 20px;
}

.chart-card {
  padding: 12px 16px;
}
</style>
