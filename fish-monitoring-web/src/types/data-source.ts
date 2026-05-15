// DataSource types — unified for Camera / Stream / GB28181 / Video File

export type DataSourceType = 'camera' | 'stream' | 'gb28181' | 'video'
export type ProtocolType = 'rtsp' | 'rtmp' | 'http' | 'https' | 'hls' | 'flv' | 'gb28181'
export type DataSourceStatus = 'online' | 'offline' | 'unknown'
export type RunStatus = 'idle' | 'running' | 'error' | 'registering'

export interface GBChannel {
  id: string
  name: string
  status: 'online' | 'offline'
  ptz: boolean
}

export interface DataSource {
  id: string
  name: string
  type: DataSourceType
  protocol: ProtocolType
  ip: string
  port: number
  username: string
  password: string
  streamUrl: string
  brand: string
  channel: string
  codec: string
  sipId: string
  sipDomain: string
  sipPort: number
  sipPassword: string
  channels: GBChannel[]
  fileName: string
  fileSize: number
  uploadProgress: number
  status: RunStatus
  onlineStatus: DataSourceStatus
  enabled: boolean
  algorithmId: string
  algorithmName: string
  detectFrequency: number
  inferenceParams?: Record<string, any>
  mainStream: string
  subStream: string
  createdAt: string
  updatedAt: string
}

export const DATASOURCE_TYPE_LABELS: Record<DataSourceType, string> = {
  camera: '摄像头',
  stream: '视频流',
  gb28181: 'GB28181',
  video: '视频文件',
}

export const PROTOCOL_LABELS: Record<ProtocolType, string> = {
  rtsp: 'RTSP',
  rtmp: 'RTMP',
  http: 'HTTP',
  https: 'HTTPS',
  hls: 'HLS',
  flv: 'FLV',
  gb28181: 'GB28181',
}

export const DATASOURCE_STATUS_LABELS: Record<DataSourceStatus, string> = {
  online: '在线',
  offline: '离线',
  unknown: '未知',
}

export const RUN_STATUS_LABELS: Record<RunStatus, string> = {
  idle: '空闲',
  running: '运行中',
  error: '异常',
  registering: '注册中',
}

export function createDefaultDataSource(type: DataSourceType): DataSource {
  const now = new Date().toISOString()
  const base: DataSource = {
    id: '',
    name: '',
    type,
    protocol: type === 'gb28181' ? 'gb28181' : 'rtsp',
    ip: '',
    port: type === 'gb28181' ? 5060 : 554,
    username: 'admin',
    password: '',
    streamUrl: '',
    brand: '',
    channel: '',
    codec: 'h264',
    sipId: '',
    sipDomain: '',
    sipPort: 5060,
    sipPassword: '',
    channels: [],
    fileName: '',
    fileSize: 0,
    uploadProgress: 0,
    status: 'idle',
    onlineStatus: 'unknown',
    enabled: true,
    algorithmId: '',
    algorithmName: '',
    detectFrequency: 5,
    inferenceParams: undefined,
    mainStream: '',
    subStream: '',
    createdAt: now,
    updatedAt: now,
  }
  return base
}
