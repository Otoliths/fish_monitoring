import { ref } from 'vue'
import type { DataSource, DataSourceType } from '../types/data-source'
import { mockDataSources } from '../mock/dataSource.mock'

// Toggle this to switch between mock and real API
const USE_MOCK = false

let idCounter = 100

function nextId(type: DataSourceType): string {
  const prefix = type === 'camera' ? 'cam' : type === 'stream' ? 'stream' : type === 'gb28181' ? 'gb' : 'video'
  return `${prefix}-${String(++idCounter).padStart(3, '0')}`
}

function delay<T>(data: T, ms = 400): Promise<T> {
  return new Promise(resolve => setTimeout(() => resolve(data), ms))
}

export function useDataSourceService() {
  const loading = ref(false)

  async function getList(): Promise<DataSource[]> {
    loading.value = true
    try {
      if (USE_MOCK) {
        return await delay([...mockDataSources])
      }
      const res = await fetch('/api/data-sources')
      return await res.json()
    } finally {
      loading.value = false
    }
  }

  async function getById(id: string): Promise<DataSource | null> {
    if (USE_MOCK) {
      const item = mockDataSources.find(d => d.id === id)
      return await delay(item || null, 200)
    }
    const res = await fetch(`/api/data-sources/${id}`)
    return await res.json()
  }

  async function create(data: Partial<DataSource>): Promise<DataSource> {
    if (USE_MOCK) {
      const now = new Date().toISOString()
      const ds: DataSource = {
        id: nextId(data.type || 'camera'),
        name: data.name || '',
        type: data.type || 'camera',
        protocol: data.protocol || 'rtsp',
        ip: data.ip || '',
        port: data.port || 554,
        username: data.username || '',
        password: data.password || '',
        streamUrl: data.streamUrl || '',
        brand: data.brand || '',
        channel: data.channel || '',
        codec: data.codec || 'h264',
        sipId: data.sipId || '',
        sipDomain: data.sipDomain || '',
        sipPort: data.sipPort || 5060,
        sipPassword: data.sipPassword || '',
        channels: data.channels || [],
        fileName: data.fileName || '',
        fileSize: data.fileSize || 0,
        uploadProgress: data.uploadProgress || 0,
        status: 'idle',
        onlineStatus: 'unknown',
        enabled: data.enabled !== undefined ? data.enabled : true,
        algorithmId: data.algorithmId || '',
        algorithmName: data.algorithmName || '',
        detectFrequency: data.detectFrequency || 5,
        mainStream: data.mainStream || '',
        subStream: data.subStream || '',
        createdAt: now,
        updatedAt: now,
      }
      mockDataSources.push(ds)
      return await delay(ds, 300)
    }
    const res = await fetch('/api/data-sources', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    })
    return await res.json()
  }

  async function update(id: string, data: Partial<DataSource>): Promise<DataSource | null> {
    if (USE_MOCK) {
      const idx = mockDataSources.findIndex(d => d.id === id)
      if (idx < 0) return null
      Object.assign(mockDataSources[idx], data, { updatedAt: new Date().toISOString() })
      return await delay(mockDataSources[idx], 300)
    }
    const res = await fetch(`/api/data-sources/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    })
    return await res.json()
  }

  async function remove(id: string): Promise<boolean> {
    if (USE_MOCK) {
      const idx = mockDataSources.findIndex(d => d.id === id)
      if (idx < 0) return false
      mockDataSources.splice(idx, 1)
      return await delay(true, 200)
    }
    const res = await fetch(`/api/data-sources/${id}`, { method: 'DELETE' })
    return res.ok
  }

  async function testConnection(id: string): Promise<{ success: boolean; message: string }> {
    if (USE_MOCK) {
      await delay(null, 800)
      return { success: true, message: '连接成功，延迟 23ms' }
    }
    const res = await fetch(`/api/data-sources/${id}/test`, { method: 'POST' })
    return await res.json()
  }

  async function startSource(id: string): Promise<{ ok: boolean; message?: string }> {
    if (USE_MOCK) {
      const item = mockDataSources.find(d => d.id === id)
      if (item) {
        item.enabled = true
        item.status = 'running'
        item.onlineStatus = 'online'
      }
      return await delay({ ok: true }, 300)
    }
    const res = await fetch(`/api/data-sources/${id}/start`, { method: 'POST' })
    return await res.json()
  }

  async function stopSource(id: string): Promise<{ ok: boolean; message?: string }> {
    if (USE_MOCK) {
      const item = mockDataSources.find(d => d.id === id)
      if (item) {
        item.enabled = false
        item.status = 'idle'
        item.onlineStatus = 'offline'
      }
      return await delay({ ok: true }, 300)
    }
    const res = await fetch(`/api/data-sources/${id}/stop`, { method: 'POST' })
    return await res.json()
  }

  async function batchEnable(ids: string[]): Promise<void> {
    if (USE_MOCK) {
      for (const id of ids) {
        const item = mockDataSources.find(d => d.id === id)
        if (item) item.enabled = true
      }
      return await delay(undefined, 300)
    }
    await fetch('/api/data-sources/batch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ids, action: 'enable' }),
    })
  }

  async function batchDisable(ids: string[]): Promise<void> {
    if (USE_MOCK) {
      for (const id of ids) {
        const item = mockDataSources.find(d => d.id === id)
        if (item) item.enabled = false
      }
      return await delay(undefined, 300)
    }
    await fetch('/api/data-sources/batch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ids, action: 'disable' }),
    })
  }

  return { loading, getList, getById, create, update, remove, testConnection, startSource, stopSource, batchEnable, batchDisable }
}
