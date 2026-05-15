import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface SystemStats {
  cpu_percent: number
  gpu_percent: number
  gpu_temp: number
  memory_percent: number
  memory_used_gb: number
  memory_total_gb: number
  disk_used_gb: number
  disk_total_gb: number
  gpu_memory_used_gb: number
  gpu_memory_total_gb: number
  cpu_history: number[]
  gpu_history: number[]
  memory_history: number[]
}

export const useSystemStore = defineStore('system', () => {
  const stats = ref<SystemStats>({
    cpu_percent: 0, gpu_percent: 0, gpu_temp: 0,
    memory_percent: 0, memory_used_gb: 0, memory_total_gb: 0,
    disk_used_gb: 0, disk_total_gb: 0,
    gpu_memory_used_gb: 0, gpu_memory_total_gb: 0,
    cpu_history: [], gpu_history: [], memory_history: [],
  })
  const loading = ref(false)
  const error = ref<string | null>(null)
  let _timer: ReturnType<typeof setInterval> | null = null

  async function fetchStats() {
    try {
      const res = await fetch('/api/system/stats')
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      stats.value = await res.json()
      error.value = null
    } catch (e: any) {
      error.value = e.message
    }
  }

  function startPolling(intervalMs = 2000) {
    stopPolling()
    fetchStats()
    _timer = setInterval(fetchStats, intervalMs)
  }

  function stopPolling() {
    if (_timer) {
      clearInterval(_timer)
      _timer = null
    }
  }

  return { stats, loading, error, fetchStats, startPolling, stopPolling }
})
