import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export interface Camera {
  id: number
  name: string
  rtsp_url: string
  codec: string
  ai_strategy: string
  detect_interval: number
  status: string
  error?: string
}

export const useCameraStore = defineStore('camera', () => {
  const cameras = ref<Camera[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)

  const onlineCount = computed(() => cameras.value.filter(c => c.status === 'online').length)

  async function fetchAll() {
    loading.value = true
    error.value = null
    try {
      const res = await fetch('/api/cameras')
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      cameras.value = await res.json()
    } catch (e: any) {
      error.value = e.message
    } finally {
      loading.value = false
    }
  }

  async function add(data: Partial<Camera>) {
    const res = await fetch('/api/cameras', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    const cam = await res.json()
    cameras.value.push(cam)
    return cam
  }

  async function update(id: number, data: Partial<Camera>) {
    const res = await fetch(`/api/cameras/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    const updated = await res.json()
    const idx = cameras.value.findIndex(c => c.id === id)
    if (idx >= 0) cameras.value[idx] = updated
    return updated
  }

  async function remove(id: number) {
    const res = await fetch(`/api/cameras/${id}`, { method: 'DELETE' })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    cameras.value = cameras.value.filter(c => c.id !== id)
  }

  async function toggleStatus(id: number) {
    const cam = cameras.value.find(c => c.id === id)
    if (!cam) return
    const newStatus = cam.status === 'online' ? 'offline' : 'online'
    const endpoint = newStatus === 'online' ? 'start' : 'stop'
    const res = await fetch(`/api/cameras/${id}/${endpoint}`, { method: 'POST' })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    cam.status = newStatus
  }

  return { cameras, loading, error, onlineCount, fetchAll, add, update, remove, toggleStatus }
})
