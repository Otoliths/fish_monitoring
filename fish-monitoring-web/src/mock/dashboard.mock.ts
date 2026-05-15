import type { Detection } from '../stores/detection'  // unused but retains pattern

// Toggle to show mock data when backend returns empty
export const USE_DASHBOARD_MOCK = false

export interface MockMetric {
  totalSpecies: number
  totalIndividuals: number
  avgConfidence: number
}

export interface MockTrendPoint {
  label: string
  speciesCount: number
  individualCount: number
}

export interface MockTopSpecies {
  name: string
  count: number
  percentage: number
}

export interface MockEventItem {
  species: string
  timestamp: string
  key: string
}

export interface MockSnapshotItem {
  species: string
  confidence: number
  timestamp: string
}

export interface MockAlertItem {
  id: number
  species: string
  level: 'critical' | 'warning' | 'info'
  level_text: string
  has_snapshot: boolean
  alarm_time: string
  camera_name: string
  confidence: number
}

// ---- Mock data ----

export const mockMetrics: MockMetric = {
  totalSpecies: 7,
  totalIndividuals: 1842,
  avgConfidence: 87.3,
}

export const mockTrendsRealtime: MockTrendPoint[] = [
  { label: '08:00', speciesCount: 3, individualCount: 45 },
  { label: '09:00', speciesCount: 5, individualCount: 82 },
  { label: '10:00', speciesCount: 6, individualCount: 127 },
  { label: '11:00', speciesCount: 7, individualCount: 198 },
  { label: '12:00', speciesCount: 6, individualCount: 165 },
  { label: '13:00', speciesCount: 5, individualCount: 143 },
]

export const mockTopSpecies: MockTopSpecies[] = [
  { name: '高原鳅', count: 523, percentage: 28.4 },
  { name: '鲫', count: 412, percentage: 22.4 },
  { name: '鲤', count: 308, percentage: 16.7 },
  { name: '泥鳅', count: 245, percentage: 13.3 },
  { name: '拉萨裸裂尻鱼', count: 189, percentage: 10.3 },
]

export const mockEvents: MockEventItem[] = [
  { species: '高原鳅', timestamp: '2026-05-14T14:32:05', key: 'evt-001' },
  { species: '鲫', timestamp: '2026-05-14T14:31:52', key: 'evt-002' },
  { species: '鲤', timestamp: '2026-05-14T14:31:38', key: 'evt-003' },
  { species: '泥鳅', timestamp: '2026-05-14T14:31:12', key: 'evt-004' },
  { species: '拉萨裸裂尻鱼', timestamp: '2026-05-14T14:30:55', key: 'evt-005' },
  { species: '高原鳅', timestamp: '2026-05-14T14:30:31', key: 'evt-006' },
  { species: '鲫', timestamp: '2026-05-14T14:30:08', key: 'evt-007' },
  { species: '麦穗鱼', timestamp: '2026-05-14T14:29:44', key: 'evt-008' },
]

export const mockSnapshots: MockSnapshotItem[] = [
  { species: '高原鳅', confidence: 0.92, timestamp: '2026-05-14T14:32:05' },
  { species: '鲫', confidence: 0.88, timestamp: '2026-05-14T14:31:52' },
  { species: '鲤', confidence: 0.95, timestamp: '2026-05-14T14:31:38' },
  { species: '泥鳅', confidence: 0.73, timestamp: '2026-05-14T14:31:12' },
]

export const mockAlerts: MockAlertItem[] = [
  { id: 24727, species: '鲫', level: 'warning', level_text: '中风险', has_snapshot: true, alarm_time: '2026-05-14 14:20:00', camera_name: 'RTSP摄像头', confidence: 0.91 },
  { id: 24726, species: '高原鳅', level: 'critical', level_text: '高风险', has_snapshot: true, alarm_time: '2026-05-14 14:18:00', camera_name: 'RTSP摄像头', confidence: 0.96 },
  { id: 24725, species: '鲤', level: 'info', level_text: '低风险', has_snapshot: true, alarm_time: '2026-05-14 14:15:00', camera_name: '拉鲁湿地', confidence: 0.82 },
  { id: 24724, species: '泥鳅', level: 'warning', level_text: '中风险', has_snapshot: true, alarm_time: '2026-05-14 14:10:00', camera_name: 'RTSP摄像头', confidence: 0.78 },
]
