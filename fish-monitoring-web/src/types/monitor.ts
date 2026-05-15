// Unified monitor model: decouples data sources from display channels.
//
// MonitorSource — what to play (camera / stream / GB28181 / local video)
// MonitorChannel — where to display (grid cell 1-9, each with independent state)

import type { DataSource } from './data-source'

// ---- Unified source descriptor (normalized from any DataSource type) ----

export interface MonitorSource {
  id: string
  name: string
  type: 'camera' | 'stream' | 'gb28181' | 'video'
  protocol: string       // rtsp | hls | flv | mp4 | gb28181 | ''
  streamUrl: string | null
  fileUrl: string | null  // direct URL for local video files (HTML5 <video> src)
  codec: string
}

// ---- Independent channel state (one per grid cell, 1-9) ----

export type ChannelStatus = 'empty' | 'connecting' | 'playing' | 'error'

export interface MonitorChannel {
  id: string            // stable key: 'channel-1' … 'channel-9'
  index: number         // 0-8
  sourceId: string | null
  source: MonitorSource | null
  status: ChannelStatus
  locked: boolean       // true after user manually selects a source
  hasFrame: boolean
  hasDetections: boolean
  detections: any[]
  lastFrameTime: string
}

// ---- Factory functions ----

export function createEmptyChannel(index: number): MonitorChannel {
  return {
    id: `channel-${index + 1}`,
    index,
    sourceId: null,
    source: null,
    status: 'empty',
    locked: false,
    hasFrame: false,
    hasDetections: false,
    detections: [],
    lastFrameTime: '',
  }
}

export function createAllChannels(): MonitorChannel[] {
  return Array.from({ length: 9 }, (_, i) => createEmptyChannel(i))
}

// ---- Source normalization: DataSource (from store) → MonitorSource ----

export function normalizeMonitorSource(ds: DataSource): MonitorSource {
  return {
    id: ds.id,
    name: ds.name,
    type: ds.type,
    protocol: ds.protocol || inferProtocol(ds),
    streamUrl: resolveStreamUrl(ds),
    fileUrl: resolveFileUrl(ds),
    codec: ds.codec || 'h264',
  }
}

function inferProtocol(ds: DataSource): string {
  if (ds.type === 'gb28181') return 'gb28181'
  if (ds.type === 'video') return 'mp4'
  return ds.protocol || 'rtsp'
}

// Resolve a playable URL from whichever fields the source type uses.
// Camera: rtsp mainStream → server-side proxy via WebSocket already handles this.
// Stream: streamUrl field.
// GB28181: streamUrl (server-side transcoded) if available.
// Video: streamUrl if set, otherwise fileName (local path served by API).
function resolveStreamUrl(ds: DataSource): string | null {
  if (ds.streamUrl && ds.streamUrl.trim()) return ds.streamUrl.trim()

  if (ds.type === 'video' && ds.fileName && ds.fileName.trim()) {
    return `/api/video/${encodeURIComponent(ds.fileName.trim())}`
  }

  // Camera: may have mainStream but no streamUrl — streamed by backend via WebSocket
  if (ds.type === 'camera' && ds.mainStream) {
    // rtsp URL can't play directly in browser; backend proxies via WebSocket
    return null
  }

  return null
}

// Resolve a direct file URL for local video playback (HTML5 <video> src).
// This is separate from streamUrl — fileUrl points to a browser-playable file.
function resolveFileUrl(ds: DataSource): string | null {
  if (ds.type !== 'video') return null
  if (ds.fileName && ds.fileName.trim()) {
    return `/api/video/${encodeURIComponent(ds.fileName.trim())}`
  }
  if (ds.streamUrl && ds.streamUrl.trim()) {
    return ds.streamUrl.trim()
  }
  return null
}
