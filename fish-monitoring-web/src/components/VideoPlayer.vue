<template>
  <div class="video-player" :class="{ 'has-detections': hasDetections }">
    <!-- HUD corner brackets -->
    <div class="hud-corners"></div>
    <!-- Scan line animation -->
    <div class="scan-line"></div>

    <!-- ===== Top Control Bar ===== -->
    <div class="player-topbar">
      <div class="ctrl-group ctrl-left">
        <el-select
          v-if="!gridMode"
          :model-value="channels[0].sourceId"
          @update:model-value="(v: string) => bindSourceToChannel(0, v)"
          size="small"
          class="source-select"
          popper-class="dark-select"
          placeholder="选择数据源"
          clearable
        >
          <el-option v-for="s in panelSources" :key="s.id" :label="s.name || s.id" :value="s.id" />
        </el-select>
        <span v-if="currentSourceName" class="source-label">{{ currentSourceName }}</span>
        <span v-if="currentAlgoName" class="algo-tag">{{ currentAlgoName }}</span>
      </div>

      <div class="ctrl-group ctrl-center">
        <button class="layout-btn" :class="{ active: !gridMode }" @click="gridMode = false" title="单画面">
          <el-icon :size="16"><PictureFilled /></el-icon>
        </button>
        <button class="layout-btn" :class="{ active: gridMode === 4 }" @click="gridMode = 4" title="4宫格">
          <el-icon :size="16"><Grid /></el-icon>
        </button>
        <button class="layout-btn" :class="{ active: gridMode === 9 }" @click="gridMode = 9" title="9宫格">
          <el-icon :size="16"><Grid /></el-icon>
          <span class="layout-num">9</span>
        </button>
      </div>

      <div class="ctrl-group ctrl-right">
        <span class="status-dot" :class="aiStatusClass" :title="aiStatusLabel"></span>
        <span class="status-dot" :class="streamStatusClass" :title="streamStatusLabel"></span>
        <button class="action-btn" @click="takeScreenshot" title="截图">
          <el-icon :size="16"><Camera /></el-icon>
        </button>
        <button class="action-btn" @click="toggleFullscreen" title="全屏">
          <el-icon :size="16"><FullScreen /></el-icon>
        </button>
        <button class="action-btn" @click="handleRefresh" title="刷新">
          <el-icon :size="16"><Refresh /></el-icon>
        </button>
      </div>
    </div>

    <!-- ===== Main Video Stage ===== -->
    <div class="player-stage" ref="stageRef">
      <!-- No active sources -->
      <div v-if="panelSources.length === 0" class="state-overlay">
        <el-icon :size="48" class="state-icon muted"><VideoCamera /></el-icon>
        <span class="state-text">请在数据接入模块启用摄像头或视频流</span>
      </div>

      <!-- Single View -->
      <template v-else-if="!gridMode">
        <div class="stage-single" ref="singleStageRef">
          <canvas
            v-show="channels[0].source && channels[0].hasFrame"
            ref="singleCanvasRef"
            class="video-canvas"
          ></canvas>
          <canvas
            v-show="channels[0].source && channels[0].hasFrame && channels[0].hasDetections"
            ref="singleOverlayRef"
            class="overlay-canvas"
          ></canvas>
          <!-- State overlay -->
          <div v-if="currentState !== 'streaming'" class="state-overlay">
            <el-icon :size="48" class="state-icon" :class="stateIconClass">
              <Loading v-if="currentState === 'connecting'" class="spin" />
              <VideoCamera v-else-if="currentState === 'no-signal'" />
              <WarningFilled v-else />
            </el-icon>
            <span class="state-text">{{ stateMessage }}</span>
            <span v-if="currentState === 'no-signal' && lastFrameTime" class="state-sub">
              最后活动: {{ lastFrameTime }}
            </span>
          </div>
        </div>
      </template>

      <!-- Grid View — iterates over visibleChannels (derived from gridMode, never clears bindings) -->
      <template v-else>
        <div class="stage-grid" :class="gridClass">
          <div
            v-for="channel in visibleChannels"
            :key="channel.id"
            class="grid-cell"
            :class="{ 'no-signal-cell': !channel.source }"
            :ref="(el) => { if (el) cellRefs[channel.index] = el as HTMLDivElement }"
          >
            <el-select
              :model-value="channel.sourceId"
              @update:model-value="(v: string) => bindSourceToChannel(channel.index, v)"
              size="small"
              class="cell-source-select"
              popper-class="dark-select"
              placeholder="选择源"
              clearable
            >
              <el-option v-for="s in panelSources" :key="s.id" :label="s.name || s.id" :value="s.id" />
            </el-select>
            <canvas
              v-show="channel.source && channel.hasFrame"
              :ref="(el) => { if (el) gridCanvasRefs[channel.index] = el as HTMLCanvasElement }"
              class="video-canvas"
            ></canvas>
            <canvas
              v-show="channel.source && channel.hasFrame && channel.hasDetections"
              :ref="(el) => { if (el) gridOverlayRefs[channel.index] = el as HTMLCanvasElement }"
              class="overlay-canvas"
            ></canvas>
            <div v-if="!channel.source" class="state-overlay mini">
              <span class="state-text">通道 {{ channel.index + 1 }}</span>
            </div>
            <div v-else-if="channel.status === 'error'" class="state-overlay mini">
              <el-icon :size="20" class="state-icon text-red"><WarningFilled /></el-icon>
              <span class="state-text">播放失败</span>
            </div>
            <div v-else-if="!channel.hasFrame" class="state-overlay mini">
              <el-icon :size="20" class="state-icon"><Loading class="spin" /></el-icon>
              <span class="state-text">等待信号...</span>
            </div>
            <div v-if="channel.source" class="cell-label">{{ channel.source.name }}</div>
          </div>
        </div>
      </template>
    </div>

    <!-- ===== Bottom Info Bar ===== -->
    <div class="player-infobar" v-if="panelSources.length > 0">
      <div class="info-left">
        <span v-if="currentSourceName">{{ currentSourceName }}</span>
        <span v-if="currentAlgoName" class="info-sep">|</span>
        <span v-if="currentAlgoName" class="info-algo">{{ currentAlgoName }}</span>
      </div>
      <div class="info-center">
        <span class="info-item fps">{{ fps }} FPS</span>
        <span class="info-sep">|</span>
        <span class="info-item" v-if="resolution">{{ resolution }}</span>
        <span class="info-sep" v-if="resolution">|</span>
        <span class="info-item latency" :class="latencyClass">{{ latency }}ms</span>
      </div>
      <div class="info-right">
        <span class="info-ws" :class="wsStatusClass">WS {{ wsStatusLabel }}</span>
        <span class="info-sep">|</span>
        <span class="info-time">{{ timestamp || '--:--:--' }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import {
  Grid, PictureFilled, FullScreen, Camera, Refresh,
  Loading, WarningFilled, VideoCamera,
} from '@element-plus/icons-vue'
import { useDataSourceStore } from '../stores/dataSource'
import { useDetectionStore } from '../stores/detection'
import { speciesColor } from '../utils/speciesColors'
import {
  type MonitorChannel,
  type MonitorSource,
  createAllChannels,
  normalizeMonitorSource,
} from '../types/monitor'

const dataSourceStore = useDataSourceStore()
const detectionStore = useDetectionStore()

// --- Unified channel model (replaces scattered per-slot state) ---
// Each of the 9 channels is a self-contained MonitorChannel with its own
// source binding, player state, detection data, and lock flag.
const channels = reactive<MonitorChannel[]>(createAllChannels())

function channelAt(slot: number): MonitorChannel {
  return channels[slot]
}

// --- DOM refs ---
const stageRef = ref<HTMLDivElement | null>(null)
const singleStageRef = ref<HTMLDivElement | null>(null)
const singleCanvasRef = ref<HTMLCanvasElement | null>(null)
const singleOverlayRef = ref<HTMLCanvasElement | null>(null)
const gridCanvasRefs = ref<HTMLCanvasElement[]>([])
const gridOverlayRefs = ref<HTMLCanvasElement[]>([])
const cellRefs = ref<HTMLDivElement[]>([])

// --- Per-channel HTML5 video elements for local video playback ---
// Each channel with a 'video' type source gets its own <video> element,
// drawn to its canvas via requestAnimationFrame.  Status is driven by
// video element events, not WebSocket frames.
const videoElements = new Map<number, HTMLVideoElement>()
const videoRafIds = new Map<number, number>()
const videoLoadTimeouts = new Map<number, ReturnType<typeof setTimeout>>()

const hasFrame = ref(false)
const gridMode = ref<number | false>(false)  // false=1, 4, 9
const fps = ref(0)
const timestamp = ref('')
const hasDetections = ref(false)
const resolution = ref('')
const latency = ref(0)
const lastFrameTime = ref('')

// Detection tracking for overlay
const prevDetections = ref<Map<number, { cx: number; cy: number }>>(new Map())
const currentDetections = ref<any[]>([])

const panelSources = computed(() => dataSourceStore.activeSources)

// Derive MonitorSource list from active DataSources (all 4 source types unified)
const availableSources = computed<MonitorSource[]>(() =>
  panelSources.value.map(normalizeMonitorSource)
)

// Grid mode determines which channels are visible — does NOT touch source bindings
const visibleChannels = computed<MonitorChannel[]>(() => {
  if (!gridMode.value) return [channels[0]]      // single
  return channels.slice(0, gridMode.value)        // 4 or 9
})

// --- Canvas contexts ---
const singleCtx = ref<CanvasRenderingContext2D | null>(null)
const singleOverlayCtx = ref<CanvasRenderingContext2D | null>(null)
const gridCtxs: (CanvasRenderingContext2D | null)[] = []
const gridOverlayCtxs: (CanvasRenderingContext2D | null)[] = []

// --- Computed ---
const gridClass = computed(() => gridMode.value === 9 ? 'grid-3x3' : 'grid-2x2')

// Bug 1 fix: When layout mode changes, Vue destroys/recreates canvas elements.
// Existing canvas contexts become invalid. Reset them so next frame re-acquires.
// Also re-create video elements for video-type channels (DOM containers are destroyed).
watch(gridMode, async (newMode) => {
  // Stop all video RAF loops before DOM is destroyed
  for (const idx of videoRafIds.keys()) {
    stopVideoRaf(idx)
  }
  // Detach video elements from old DOM containers (about to be destroyed)
  for (const [idx, el] of videoElements.entries()) {
    if (el.parentNode) el.parentNode.removeChild(el)
  }

  await nextTick()

  if (!newMode) {
    // Switching to single view: invalidate single canvas contexts
    singleCtx.value = null
    singleOverlayCtx.value = null
    // Re-attach video elements to the single stage
    for (const [idx, el] of videoElements.entries()) {
      if (idx === 0 && singleStageRef.value) {
        singleStageRef.value.appendChild(el)
        startVideoRaf(idx)
      }
    }
  } else {
    // Switching to grid: invalidate all grid canvas contexts
    for (let i = 0; i < 9; i++) {
      gridCtxs[i] = null
      gridOverlayCtxs[i] = null
    }
    // Re-attach video elements to their grid cells
    for (const [idx, el] of videoElements.entries()) {
      const cell = cellRefs.value[idx]
      if (cell) {
        cell.appendChild(el)
        startVideoRaf(idx)
      }
    }
  }
})

// ---- Source → Channel binding ----

function destroyVideoPlayer(channelIndex: number) {
  stopVideoRaf(channelIndex)
  const el = videoElements.get(channelIndex)
  if (el) {
    el.pause()
    el.removeAttribute('src')
    el.load()
    if (el.parentNode) el.parentNode.removeChild(el)
    videoElements.delete(channelIndex)
  }
  const timeout = videoLoadTimeouts.get(channelIndex)
  if (timeout) {
    clearTimeout(timeout)
    videoLoadTimeouts.delete(channelIndex)
  }
}

function setupVideoPlayer(channelIndex: number, ch: MonitorChannel) {
  const source = ch.source
  if (!source || source.type !== 'video' || !source.fileUrl) return

  // Destroy any existing video for this channel first
  destroyVideoPlayer(channelIndex)

  const videoEl = document.createElement('video')
  videoEl.setAttribute('crossorigin', 'anonymous')
  videoEl.setAttribute('playsinline', '')
  videoEl.setAttribute('preload', 'auto')
  videoEl.muted = true
  videoEl.loop = true
  videoEl.style.cssText = 'position:absolute;width:1px;height:1px;opacity:0;pointer-events:none;z-index:-1'

  // Append to the grid cell or single stage so the element is in DOM
  const container = !gridMode.value
    ? singleStageRef.value
    : cellRefs.value[channelIndex]
  if (container) {
    container.appendChild(videoEl)
  }

  videoElements.set(channelIndex, videoEl)

  // Timeout: if video doesn't start playing within 8s, mark error
  const timeout = setTimeout(() => {
    if (ch.status === 'connecting') {
      ch.status = 'error'
      console.warn(`[VideoPlayer] channel ${channelIndex} video load timeout: ${source.fileUrl}`)
    }
    videoLoadTimeouts.delete(channelIndex)
  }, 8000)
  videoLoadTimeouts.set(channelIndex, timeout)

  videoEl.onloadedmetadata = () => {
    ch.status = 'connecting'
  }

  videoEl.oncanplay = () => {
    // Video is ready to play
  }

  videoEl.onplaying = () => {
    const t = videoLoadTimeouts.get(channelIndex)
    if (t) { clearTimeout(t); videoLoadTimeouts.delete(channelIndex) }
    ch.status = 'playing'
    ch.hasFrame = true
    startVideoRaf(channelIndex)
  }

  videoEl.onerror = () => {
    const t = videoLoadTimeouts.get(channelIndex)
    if (t) { clearTimeout(t); videoLoadTimeouts.delete(channelIndex) }
    ch.status = 'error'
    const err = videoEl.error
    console.error(`[VideoPlayer] channel ${channelIndex} video error:`, err?.message || err, source.fileUrl)
  }

  videoEl.onended = () => {
    // Loop handles restart; if not looping, mark as ended
    if (!videoEl.loop) {
      ch.status = 'error'
    }
  }

  videoEl.onwaiting = () => {
    // Buffering — keep current status
  }

  videoEl.src = source.fileUrl
  videoEl.load()
  videoEl.play().catch((err) => {
    console.error(`[VideoPlayer] channel ${channelIndex} play() failed:`, err, source.fileUrl)
    ch.status = 'error'
  })
}

function startVideoRaf(channelIndex: number) {
  stopVideoRaf(channelIndex)

  const videoEl = videoElements.get(channelIndex)
  if (!videoEl) return

  function draw() {
    const id = videoRafIds.get(channelIndex)
    if (id === undefined) return // stopped

    const ch = channelAt(channelIndex)
    if (!ch.source) {
      stopVideoRaf(channelIndex)
      return
    }

    const el = videoElements.get(channelIndex)
    if (!el) {
      stopVideoRaf(channelIndex)
      return
    }

    if (el.readyState >= 2 && !el.paused) {
      // Draw video frame to the channel's canvas
      const canvas = !gridMode.value
        ? singleCanvasRef.value
        : gridCanvasRefs.value[channelIndex]
      const container = !gridMode.value
        ? singleStageRef.value
        : cellRefs.value[channelIndex]

      if (canvas && container) {
        let ctx: CanvasRenderingContext2D | null = null
        if (!gridMode.value) {
          if (!singleCtx.value) singleCtx.value = canvas.getContext('2d')
          ctx = singleCtx.value
        } else {
          if (!gridCtxs[channelIndex]) gridCtxs[channelIndex] = canvas.getContext('2d')
          ctx = gridCtxs[channelIndex]
        }
        if (ctx) {
          drawToCanvas(canvas, ctx, el, container)
          ch.hasFrame = true
          ch.status = 'playing'
          if (ch.lastFrameTime === '') {
            ch.lastFrameTime = new Date().toLocaleTimeString()
          }
        }
      }
    }

    videoRafIds.set(channelIndex, requestAnimationFrame(draw))
  }

  videoRafIds.set(channelIndex, requestAnimationFrame(draw))
}

function stopVideoRaf(channelIndex: number) {
  const id = videoRafIds.get(channelIndex)
  if (id !== undefined) {
    cancelAnimationFrame(id)
    videoRafIds.delete(channelIndex)
  }
}

function bindSourceToChannel(channelIndex: number, dsId: string | undefined) {
  const ch = channelAt(channelIndex)

  // Destroy any existing video player for this channel before re-binding
  if (ch.source?.type === 'video') {
    destroyVideoPlayer(channelIndex)
  }

  ch.sourceId = dsId || null

  if (dsId) {
    // Normalize from DataSource store to unified MonitorSource
    const ds = panelSources.value.find(s => s.id === dsId)
    ch.source = ds ? normalizeMonitorSource(ds) : null
    ch.locked = true
    ch.status = 'connecting'
    ch.hasFrame = false
    ch.hasDetections = false
    ch.detections = []
    ch.lastFrameTime = ''

    // For local video sources, create an HTML5 <video> element
    if (ch.source && ch.source.type === 'video' && ch.source.fileUrl) {
      // Defer so DOM refs (cellRefs, singleStageRef) are ready
      nextTick(() => {
        setupVideoPlayer(channelIndex, ch)
      })
    }
  } else {
    ch.source = null
    ch.locked = false
    ch.status = 'empty'
  }
}

function selectedSource(slot: number): MonitorSource | undefined {
  return channelAt(slot).source ?? undefined
}

function selectedSourceName(slot: number): string | undefined {
  return channelAt(slot).source?.name
}

const currentSourceName = computed(() => channels[0].source?.name)
const currentAlgoName = computed(() => {
  const ds = panelSources.value.find(s => s.id === channels[0].sourceId)
  return ds?.algorithmName
})

// --- Player state ---
type PlayerState = 'no-source' | 'connecting' | 'no-signal' | 'offline' | 'error' | 'streaming'

const currentState = computed<PlayerState>(() => {
  if (panelSources.value.length === 0) return 'no-source'
  const ch0 = channelAt(0)
  if (!ch0.source) return 'no-source'
  // For local video channels, status is driven by HTML5 video events (not WebSocket)
  if (ch0.source.type === 'video') {
    if (ch0.status === 'error') return 'error'
    if (ch0.status === 'connecting') return 'connecting'
    if (!ch0.hasFrame) return 'no-signal'
    return 'streaming'
  }
  if (!detectionStore.connected) return 'connecting'
  const raw = panelSources.value.find(s => s.id === ch0.sourceId)
  if (raw?.onlineStatus === 'offline') return 'offline'
  if (raw?.status === 'error') return 'error'
  if (!ch0.hasFrame) return 'no-signal'
  return 'streaming'
})

const stateMessages: Record<PlayerState, string> = {
  'no-source': '请选择数据源',
  'connecting': '正在连接视频流...',
  'no-signal': '等待视频信号...',
  'offline': '摄像头离线',
  'error': '推理异常',
  'streaming': '',
}

const stateMessage = computed(() => stateMessages[currentState.value])

const stateIconClass = computed(() => ({
  'spin': currentState.value === 'connecting',
  'text-cyan': currentState.value === 'connecting' || currentState.value === 'no-signal',
  'text-red': currentState.value === 'error' || currentState.value === 'offline',
  'text-muted': currentState.value === 'no-source',
}))

// --- Status indicators ---
const aiStatusClass = computed(() => hasDetections.value ? 'detecting' : 'idle')
const aiStatusLabel = computed(() => hasDetections.value ? 'AI 检测中' : 'AI 待机')
const streamStatusClass = computed(() => {
  if (!detectionStore.connected) return 'offline'
  if (!hasFrame.value) return 'connecting'
  return 'online'
})
const streamStatusLabel = computed(() => {
  if (!detectionStore.connected) return '流断开'
  if (!hasFrame.value) return '等待流'
  return '流在线'
})

const wsStatusClass = computed(() => detectionStore.connected ? 'online' : 'offline')
const wsStatusLabel = computed(() => detectionStore.connected ? '已连接' : '断开')

const latencyClass = computed(() => {
  if (latency.value < 100) return 'good'
  if (latency.value < 500) return 'warn'
  return 'bad'
})

// --- Canvas rendering ---
function sizeCanvas(canvas: HTMLCanvasElement, container: HTMLElement, imgW: number, imgH: number) {
  const rect = container.getBoundingClientRect()
  const dpr = window.devicePixelRatio || 1
  const maxW = rect.width * dpr
  const maxH = rect.height * dpr
  const scale = Math.min(maxW / imgW, maxH / imgH)
  canvas.width = Math.round(imgW * scale)
  canvas.height = Math.round(imgH * scale)
  canvas.style.width = Math.round(canvas.width / dpr) + 'px'
  canvas.style.height = Math.round(canvas.height / dpr) + 'px'
  return scale
}

function drawToCanvas(canvas: HTMLCanvasElement, ctx: CanvasRenderingContext2D, source: CanvasImageSource, container: HTMLElement): number {
  const w = (source as any).naturalWidth || (source as any).videoWidth || 0
  const h = (source as any).naturalHeight || (source as any).videoHeight || 0
  if (w === 0 || h === 0) return 0
  const scale = sizeCanvas(canvas, container, w, h)
  ctx.setTransform(scale, 0, 0, scale, 0, 0)
  ctx.drawImage(source, 0, 0)
  return scale
}

// --- Overlay drawing ---
function drawOverlay(ctx: CanvasRenderingContext2D, canvas: HTMLCanvasElement, dets: any[], scale: number) {
  ctx.clearRect(0, 0, canvas.width, canvas.height)
  ctx.setTransform(scale, 0, 0, scale, 0, 0)

  for (const d of dets) {
    const color = speciesColor(d.species)
    const [x1, y1, x2, y2] = d.bbox
    const w = x2 - x1
    const h = y2 - y1

    // Track ID at top-left of bbox
    if (d.track_id) {
      ctx.font = 'bold 11px "JetBrains Mono", monospace'
      const idText = `#${d.track_id}`
      const tw = ctx.measureText(idText).width + 4
      ctx.fillStyle = color
      ctx.fillRect(x1, Math.max(0, y1 - 16), tw, 16)
      ctx.fillStyle = '#000'
      ctx.fillText(idText, x1 + 2, Math.max(0, y1 - 4))
    }

    // Length at bottom of bbox
    if (d.length_cm > 0) {
      ctx.font = '10px "JetBrains Mono", monospace'
      const lenText = `${d.length_cm}cm`
      const lw = ctx.measureText(lenText).width + 4
      const ly = y2 + 2
      ctx.fillStyle = 'rgba(0,0,0,0.7)'
      ctx.fillRect(x1, ly, lw, 16)
      ctx.fillStyle = color
      ctx.fillText(lenText, x1 + 2, ly + 12)
    }

    // Direction arrow
    const cx = x1 + w / 2
    const cy = y1 + h / 2
    const prev = prevDetections.value.get(d.track_id)
    if (prev) {
      const dx = cx - prev.cx
      const dy = cy - prev.cy
      const dist = Math.sqrt(dx * dx + dy * dy)
      if (dist > 3) {
        const ax = dx / dist
        const ay = dy / dist
        const arrowLen = Math.min(dist * 2, 30)
        const tipX = cx + ax * arrowLen
        const tipY = cy + ay * arrowLen
        ctx.strokeStyle = color
        ctx.lineWidth = 2
        ctx.globalAlpha = 0.7
        ctx.beginPath()
        ctx.moveTo(cx, cy)
        ctx.lineTo(tipX, tipY)
        ctx.stroke()
        // Arrowhead
        ctx.beginPath()
        ctx.moveTo(tipX, tipY)
        ctx.lineTo(tipX - ax * 8 + ay * 4, tipY - ay * 8 - ax * 4)
        ctx.lineTo(tipX - ax * 8 - ay * 4, tipY - ay * 8 + ax * 4)
        ctx.closePath()
        ctx.fillStyle = color
        ctx.fill()
        ctx.globalAlpha = 1
      }
    }
    prevDetections.value.set(d.track_id, { cx, cy })
  }

  // Detection count badge top-right
  if (dets.length > 0) {
    ctx.font = 'bold 13px "JetBrains Mono", monospace'
    const countText = `DETECTIONS: ${dets.length}`
    const tw = ctx.measureText(countText).width + 12
    const bx = canvas.width / scale - tw - 12
    ctx.fillStyle = 'rgba(0,0,0,0.7)'
    ctx.fillRect(bx, 8, tw, 24)
    ctx.fillStyle = '#00ff88'
    ctx.fillText(countText, bx + 6, 26)
  }
}

// --- Frame handler (per-channel routing via unified channel model) ---
let lastFrameTs = 0

function handleNewFrame(e: CustomEvent) {
  const { jpeg, detections, frameInfo } = e.detail
  const frameCameraName: string = frameInfo?.camera_id || ''

  // Global stats (from latest frame regardless of source)
  fps.value = frameInfo?.fps || 0
  timestamp.value = frameInfo?.timestamp || ''

  const now = Date.now()
  if (lastFrameTs > 0) {
    latency.value = now - lastFrameTs
  }
  lastFrameTs = now

  const blob = new Blob([jpeg], { type: 'image/jpeg' })
  const url = URL.createObjectURL(blob)
  const img = new Image()
  img.onload = () => {
    resolution.value = `${img.naturalWidth}x${img.naturalHeight}`

    // --- Single view: render only if frame camera matches channel 0 source name ---
    // Skip video-type channels — they are rendered by RAF from HTML5 <video> element
    if (!gridMode.value && singleCanvasRef.value && singleStageRef.value) {
      const ch = channelAt(0)
      if (ch.source && ch.source.type !== 'video' && ch.source.name === frameCameraName) {
        if (!singleCtx.value) singleCtx.value = singleCanvasRef.value.getContext('2d')
        const videoScale = drawToCanvas(singleCanvasRef.value, singleCtx.value!, img, singleStageRef.value)
        ch.hasFrame = true
        ch.lastFrameTime = new Date().toLocaleTimeString()

        if (detections?.length > 0) {
          ch.hasDetections = true
          ch.detections = detections
          if (singleOverlayRef.value && videoScale > 0) {
            if (!singleOverlayCtx.value) singleOverlayCtx.value = singleOverlayRef.value.getContext('2d')
            // Size overlay canvas to match video canvas (same scale, same container → exact overlap)
            sizeCanvas(singleOverlayRef.value, singleStageRef.value, img.width, img.height)
            drawOverlay(singleOverlayCtx.value!, singleOverlayRef.value, detections, videoScale)
          }
        } else {
          ch.hasDetections = false
          ch.detections = []
        }
      }
    }

    // --- Grid view: route frame to each channel whose source name matches ---
    // Skip video-type channels — they are rendered by RAF from HTML5 <video> element
    visibleChannels.value.forEach((ch) => {
      if (!ch.source) return
      if (ch.source.type === 'video') return
      if (ch.source.name !== frameCameraName) return

      const i = ch.index
      const cell = cellRefs.value[i]
      if (!cell) return

      // Draw video frame
      const canvas = gridCanvasRefs.value[i]
      if (!canvas) return
      if (!gridCtxs[i]) gridCtxs[i] = canvas.getContext('2d')
      const videoScale = drawToCanvas(canvas, gridCtxs[i]!, img, cell)

      // Track per-channel state directly on the channel object
      ch.status = 'playing'
      ch.hasFrame = true
      ch.lastFrameTime = new Date().toLocaleTimeString()

      // Draw detection overlay for THIS channel only
      if (detections?.length > 0) {
        ch.hasDetections = true
        ch.detections = detections
        const overlayCanvas = gridOverlayRefs.value[i]
        if (overlayCanvas && videoScale > 0) {
          if (!gridOverlayCtxs[i]) gridOverlayCtxs[i] = overlayCanvas.getContext('2d')
          // Size overlay canvas to match video canvas (same scale, same container → exact overlap)
          sizeCanvas(overlayCanvas, cell, img.width, img.height)
          drawOverlay(gridOverlayCtxs[i]!, overlayCanvas, detections, videoScale)
        }
      } else {
        ch.hasDetections = false
        ch.detections = []
      }
    })

    URL.revokeObjectURL(url)

    // Update global aggregates from any active channel
    lastFrameTime.value = new Date().toLocaleTimeString()
    hasFrame.value = channels.some(c => c.hasFrame)
    hasDetections.value = channels.some(c => c.hasDetections)
    currentDetections.value = detections || []

    // Cleanup stale track IDs from prevDetections
    const activeIds = new Set((detections || []).map((d: any) => d.track_id))
    for (const id of prevDetections.value.keys()) {
      if (!activeIds.has(id)) prevDetections.value.delete(id)
    }
  }
  img.src = url
}

// --- Actions ---
function takeScreenshot() {
  const canvas = singleCanvasRef.value
  if (!canvas) return
  const link = document.createElement('a')
  link.download = `screenshot-${Date.now()}.png`
  link.href = canvas.toDataURL('image/png')
  link.click()
}

function toggleFullscreen() {
  const el = stageRef.value
  if (!el) return
  if (document.fullscreenElement) {
    document.exitFullscreen()
  } else {
    el.requestFullscreen()
  }
}

async function handleRefresh() {
  hasFrame.value = false
  // Reset per-channel frame state (preserves source bindings)
  channels.forEach(ch => {
    ch.hasFrame = false
    ch.hasDetections = false
    ch.detections = []
    ch.lastFrameTime = ''
    if (ch.source) {
      ch.status = 'connecting'
      // Re-create video players for video-type channels
      if (ch.source.type === 'video' && ch.source.fileUrl) {
        destroyVideoPlayer(ch.index)
        nextTick(() => {
          setupVideoPlayer(ch.index, ch)
        })
      }
    }
  })
  await dataSourceStore.fetchAll()
}

// --- Lifecycle ---
onMounted(async () => {
  await dataSourceStore.fetchAll()
  await nextTick()
  // Bug 2 fix: do NOT auto-assign running sources.
  // Dashboard stays idle until user explicitly selects a source in the dropdown.
  window.addEventListener('new-frame', handleNewFrame as EventListener)
})

onUnmounted(() => {
  window.removeEventListener('new-frame', handleNewFrame as EventListener)
  // Destroy all video players
  for (const idx of videoElements.keys()) {
    destroyVideoPlayer(idx)
  }
})
</script>

<style lang="scss" scoped>
// ===== Player Shell =====
.video-player {
  position: relative;
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  background: rgba(0, 0, 0, 0.35);
  border: 1px solid rgba(0, 150, 255, 0.18);
  border-radius: 6px;
  box-shadow:
    0 0 20px rgba(0, 150, 255, 0.08),
    inset 0 0 20px rgba(0, 150, 255, 0.03);
  overflow: hidden;
  transition: border-color 0.3s;

  &.has-detections {
    border-color: rgba(0, 255, 136, 0.3);
    box-shadow:
      0 0 20px rgba(0, 255, 136, 0.08),
      inset 0 0 20px rgba(0, 255, 136, 0.03);
  }
}

// ===== HUD Corners =====
.hud-corners {
  pointer-events: none;
  position: absolute;
  inset: 0;
  z-index: 10;

  &::before, &::after {
    content: '';
    position: absolute;
    width: 26px;
    height: 26px;
    border-color: var(--accent-cyan);
    border-style: solid;
    opacity: 0.65;
    transition: opacity 0.3s;
  }
  // Top-left
  &::before {
    top: 6px; left: 6px;
    border-width: 2px 0 0 2px;
    border-radius: 2px 0 0 0;
  }
}

// Bottom-right corner via ::after
.hud-corners::after {
  bottom: 6px; right: 6px;
  border-width: 0 2px 2px 0;
  border-radius: 0 0 2px 0;
}

// Top-right and bottom-left via container pseudo
.video-player::before {
  content: '';
  pointer-events: none;
  position: absolute;
  top: 6px; right: 6px;
  width: 26px; height: 26px;
  border: 2px solid var(--accent-cyan);
  border-width: 2px 2px 0 0;
  border-radius: 0 2px 0 0;
  opacity: 0.65;
  z-index: 10;
}

.video-player::after {
  content: '';
  pointer-events: none;
  position: absolute;
  bottom: 6px; left: 6px;
  width: 26px; height: 26px;
  border: 2px solid var(--accent-cyan);
  border-width: 0 0 2px 2px;
  border-radius: 0 0 0 2px;
  opacity: 0.65;
  z-index: 10;
}

// ===== Scan Line =====
.scan-line {
  pointer-events: none;
  position: absolute;
  inset: 0;
  z-index: 9;
  overflow: hidden;
  opacity: 0.06;

  &::before {
    content: '';
    position: absolute;
    left: 0;
    width: 100%;
    height: 2px;
    background: var(--accent-cyan);
    animation: scanLine 8s linear infinite;
  }
}

@keyframes scanLine {
  0% { top: -2px; }
  100% { top: 100%; }
}

// ===== Top Bar =====
.player-topbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 14px;
  gap: 12px;
  flex-shrink: 0;
  background: rgba(0, 0, 0, 0.25);
  border-bottom: 1px solid rgba(0, 150, 255, 0.1);
  z-index: 11;
}

.ctrl-group {
  display: flex;
  align-items: center;
  gap: 8px;
}

.source-select {
  width: 150px;
}

.source-label {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
  max-width: 140px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.algo-tag {
  font-size: 10px;
  padding: 2px 8px;
  border-radius: 3px;
  background: rgba(0, 212, 255, 0.12);
  color: var(--accent-cyan);
  white-space: nowrap;
}

// Layout buttons
.layout-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 2px;
  width: 30px;
  height: 30px;
  background: rgba(0, 150, 255, 0.1);
  border: 1px solid rgba(0, 150, 255, 0.2);
  border-radius: 4px;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all 0.2s;
  position: relative;

  &:hover {
    background: rgba(0, 150, 255, 0.2);
    color: var(--text-primary);
  }

  &.active {
    background: rgba(0, 200, 255, 0.2);
    border-color: var(--accent-cyan);
    color: var(--accent-cyan);
    box-shadow: 0 0 8px rgba(0, 200, 255, 0.2);
  }

  .layout-num {
    font-size: 9px;
    font-weight: bold;
    position: absolute;
    bottom: 1px;
    right: 4px;
  }
}

// Action buttons
.action-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  background: transparent;
  border: 1px solid transparent;
  border-radius: 4px;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all 0.2s;

  &:hover {
    background: rgba(0, 150, 255, 0.15);
    border-color: rgba(0, 150, 255, 0.25);
    color: var(--accent-cyan);
  }
}

// Status dots
.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;

  &.detecting {
    background: var(--accent-green);
    box-shadow: 0 0 8px var(--accent-green);
    animation: statusPulse 1.5s infinite;
  }
  &.idle {
    background: #556;
    box-shadow: 0 0 2px #556;
  }
  &.online {
    background: var(--accent-green);
    box-shadow: 0 0 6px var(--accent-green);
  }
  &.offline {
    background: var(--accent-red);
    box-shadow: 0 0 6px var(--accent-red);
  }
  &.connecting {
    background: var(--accent-yellow);
    box-shadow: 0 0 6px var(--accent-yellow);
    animation: statusPulse 1s infinite;
  }
}

@keyframes statusPulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

// ===== Stage =====
.player-stage {
  flex: 1;
  min-height: 0;
  position: relative;
  background: #000;
}

.stage-single {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.video-canvas, .overlay-canvas {
  position: absolute;
  top: 0;
  right: 0;
  bottom: 0;
  left: 0;
  margin: auto;
  pointer-events: none;
}

// ===== Grid =====
.stage-grid {
  position: absolute;
  inset: 0;
  display: grid;
  gap: 4px;
  padding: 4px;

  &.grid-2x2 {
    grid-template-columns: 1fr 1fr;
    grid-template-rows: 1fr 1fr;
  }

  &.grid-3x3 {
    grid-template-columns: 1fr 1fr 1fr;
    grid-template-rows: 1fr 1fr 1fr;
  }
}

.grid-cell {
  position: relative;
  background: #000;
  border: 1px solid rgba(0, 150, 255, 0.15);
  border-radius: 3px;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 0;
  min-width: 0;

  &.no-signal-cell {
    border-style: dashed;
    border-color: rgba(255, 255, 255, 0.08);
  }

  .video-canvas, .overlay-canvas {
    position: absolute;
    pointer-events: none;
    max-width: 100%;
    max-height: 100%;
  }
}

.cell-source-select {
  position: absolute;
  top: 4px;
  left: 4px;
  width: 110px;
  z-index: 5;
}

.cell-label {
  position: absolute;
  bottom: 4px;
  left: 4px;
  font-size: 10px;
  color: #fff;
  background: rgba(0, 0, 0, 0.6);
  padding: 1px 6px;
  border-radius: 2px;
  pointer-events: none;
  z-index: 3;
}

// ===== State Overlays =====
.state-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  background: rgba(0, 0, 0, 0.5);
  z-index: 3;
  pointer-events: none;

  &.mini {
    gap: 4px;
    background: rgba(0, 0, 0, 0.4);
  }
}

.state-icon {
  color: var(--text-secondary);

  &.text-cyan { color: var(--accent-cyan); }
  &.text-red { color: var(--accent-red); }
  &.text-muted { color: var(--text-secondary); }

  &.spin {
    animation: rotate 1.5s linear infinite;
  }
}

@keyframes rotate {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.state-text {
  font-size: 14px;
  color: var(--text-secondary);
  letter-spacing: 1px;

  .mini & {
    font-size: 11px;
  }
}

.state-sub {
  font-size: 11px;
  color: var(--text-secondary);
  opacity: 0.7;
  font-family: 'JetBrains Mono', monospace;
}

// ===== Info Bar =====
.player-infobar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 14px;
  background: rgba(0, 0, 0, 0.3);
  border-top: 1px solid rgba(0, 150, 255, 0.1);
  font-size: 11px;
  font-family: 'JetBrains Mono', monospace;
  color: var(--text-secondary);
  flex-shrink: 0;
  z-index: 11;
}

.info-left, .info-center, .info-right {
  display: flex;
  align-items: center;
  gap: 6px;
}

.info-sep {
  color: rgba(255, 255, 255, 0.12);
}

.info-algo {
  color: var(--accent-cyan);
}

.info-item {
  &.fps { color: var(--accent-green); font-weight: bold; }
  &.latency {
    &.good { color: var(--accent-green); }
    &.warn { color: var(--accent-yellow); }
    &.bad { color: var(--accent-red); }
  }
}

.info-ws {
  &.online { color: var(--accent-green); }
  &.offline { color: var(--accent-red); }
}

.info-time {
  color: var(--accent-blue);
}

// ===== Dark select dropdown =====
:deep(.el-select) {
  .el-input__wrapper {
    background: rgba(0, 0, 0, 0.4);
    box-shadow: none;
    border: 1px solid rgba(0, 150, 255, 0.2);
  }
}

// ===== Fullscreen =====
.player-stage:fullscreen {
  background: #000;
}
</style>

<style lang="scss">
// Global dark dropdown for select (non-scoped so it reaches teleported popper)
.dark-select {
  background: #0d1f35 !important;
  border: 1px solid rgba(0, 150, 255, 0.3) !important;

  .el-select-dropdown__item {
    color: #c0d0e0;
    &.hover, &:hover { background: rgba(0, 150, 255, 0.15); }
    &.selected { color: var(--accent-cyan); }
  }
}
</style>
