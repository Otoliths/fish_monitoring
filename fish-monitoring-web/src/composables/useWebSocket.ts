import { ref, onUnmounted } from 'vue'
import { useDetectionStore } from '../stores/detection'
import type { Detection, FrameInfo } from '../stores/detection'

export function useWebSocket() {
  const store = useDetectionStore()
  const ws = ref<WebSocket | null>(null)
  const reconnectTimer = ref<ReturnType<typeof setInterval> | null>(null)

  function parseFrameMessage(data: ArrayBuffer) {
    const buf = new Uint8Array(data)
    const view = new DataView(buf.buffer, buf.byteOffset, buf.byteLength)

    // Read 4-byte JSON header length (uint32 LE)
    const jsonLen = view.getUint32(0, true)

    // Parse JSON header
    const jsonBytes = buf.slice(4, 4 + jsonLen)
    const header = JSON.parse(new TextDecoder().decode(jsonBytes))

    // Extract JPEG frame
    const jpegBytes = buf.slice(4 + jsonLen)

    const frameInfo: FrameInfo = {
      fps: header.fps || 0,
      timestamp: header.timestamp || '',
      camera_id: header.camera_id || 'cam_01',
    }

    const detections: Detection[] = (header.detections || []).map((d: any) => ({
      track_id: d.track_id || 0,
      species: d.species || 'fish',
      confidence: d.confidence || 0,
      bbox: d.bbox || [],
      length_cm: d.length_cm || 0,
    }))

    return { frameInfo, detections, jpegBytes }
  }

  function connect() {
    if (ws.value) ws.value.close()

    const proto = location.protocol === 'https:' ? 'wss:' : 'ws:'
    const url = `${proto}//${location.host}/ws/stream`
    const socket = new WebSocket(url)
    socket.binaryType = 'arraybuffer'
    ws.value = socket

    socket.onopen = () => {
      store.setConnected(true)
    }

    socket.onmessage = (e) => {
      if (typeof e.data === 'string') return
      try {
        const { frameInfo, detections, jpegBytes } = parseFrameMessage(e.data as ArrayBuffer)
        store.updateFromFrame(frameInfo, detections)
        // Dispatch custom event with JPEG for VideoPlayer component
        window.dispatchEvent(new CustomEvent('new-frame', {
          detail: { jpeg: jpegBytes, detections, frameInfo }
        }))
      } catch (err) {
        console.error('Frame parse error:', err)
      }
    }

    socket.onclose = () => {
      store.setConnected(false)
      scheduleReconnect()
    }

    socket.onerror = () => {
      socket.close()
    }
  }

  function scheduleReconnect() {
    if (reconnectTimer.value) return
    reconnectTimer.value = setInterval(() => {
      connect()
      if (ws.value && ws.value.readyState === WebSocket.OPEN) {
        clearInterval(reconnectTimer.value!)
        reconnectTimer.value = null
      }
    }, 3000)
  }

  function disconnect() {
    if (reconnectTimer.value) {
      clearInterval(reconnectTimer.value)
      reconnectTimer.value = null
    }
    if (ws.value) {
      ws.value.close()
      ws.value = null
    }
  }

  onUnmounted(disconnect)

  return { connect, disconnect }
}
