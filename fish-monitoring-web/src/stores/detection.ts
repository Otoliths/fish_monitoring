import { defineStore } from 'pinia'
import { ref, computed, watch } from 'vue'
import { useDataSourceStore } from './dataSource'

export interface Detection {
  track_id: number
  species: string
  confidence: number
  bbox: number[]
  length_cm: number
  timestamp?: string
  camera_name?: string
}

export interface FrameInfo {
  fps: number
  timestamp: string
  camera_id: string
}

export const useDetectionStore = defineStore('detection', () => {
  const connected = ref(false)
  const currentFps = ref(0)
  const currentTimestamp = ref('')
  const detections = ref<Detection[]>([])
  const detectionHistory = ref<Detection[]>([])
  const maxHistory = 2000

  // Dashboard is active whenever at least one data source is enabled on the backend.
  // Defaults to true (optimistic) so the brief window before fetchAll() completes
  // doesn't discard frames. The watcher below corrects it once sources are known.
  const dashboardActive = ref(true)

  const dsStore = useDataSourceStore()
  watch(
    () => dsStore.activeSources.length,
    (len) => {
      if (len > 0) {
        dashboardActive.value = true
      } else if (!dsStore.loading && dsStore.dataSources.length > 0) {
        // Fetch completed, sources exist but none enabled — stop processing
        dashboardActive.value = false
        detections.value = []
        currentFps.value = 0
      }
      // If len === 0 and still loading or no sources at all, keep current state
    },
    { immediate: true }
  )

  const detectionCount = computed(() => detections.value.length)
  const speciesList = computed(() => {
    const map = new Map<string, number>()
    detectionHistory.value.forEach(d => {
      map.set(d.species, (map.get(d.species) || 0) + 1)
    })
    return Array.from(map.entries())
      .map(([species, count]) => ({ species, count }))
      .sort((a, b) => b.count - a.count)
  })

  function updateFromFrame(frameInfo: FrameInfo, newDetections: Detection[]) {
    // Bug 2 fix: discard all detection data when no source is actively selected
    if (!dashboardActive.value) return

    currentFps.value = frameInfo.fps
    currentTimestamp.value = frameInfo.timestamp
    detections.value = newDetections
    if (newDetections.length > 0) {
      const stamped = newDetections.map(d => ({
        ...d,
        timestamp: frameInfo.timestamp,
        camera_name: frameInfo.camera_id || '鱼道摄像头 #1',
      }))
      detectionHistory.value.push(...stamped)
      if (detectionHistory.value.length > maxHistory) {
        detectionHistory.value = detectionHistory.value.slice(-maxHistory)
      }
    }
  }

  function setDashboardActive(active: boolean) {
    dashboardActive.value = active
    if (!active) {
      // Clear runtime detection data so modules show idle state immediately
      detections.value = []
      currentFps.value = 0
    }
  }

  function setConnected(val: boolean) {
    connected.value = val
  }

  return {
    connected, currentFps, currentTimestamp, detections,
    detectionHistory, detectionCount, speciesList,
    dashboardActive,
    updateFromFrame, setConnected, setDashboardActive,
  }
})
