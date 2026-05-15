import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { DataSource, DataSourceType } from '../types/data-source'
import { useDataSourceService } from '../services/dataSourceService'

export const useDataSourceStore = defineStore('dataSource', () => {
  const dataSources = ref<DataSource[]>([])
  const loading = ref(false)

  const service = useDataSourceService()

  const cameras = computed(() => dataSources.value.filter(d => d.type === 'camera'))
  const streams = computed(() => dataSources.value.filter(d => d.type === 'stream'))
  const activeSources = computed(() =>
    dataSources.value.filter(d => d.enabled)
  )

  async function fetchAll() {
    loading.value = true
    try {
      dataSources.value = await service.getList()
    } finally {
      loading.value = false
    }
  }

  async function create(data: Partial<DataSource>): Promise<DataSource> {
    const ds = await service.create(data)
    dataSources.value.push(ds)
    return ds
  }

  async function update(id: string, data: Partial<DataSource>): Promise<DataSource | null> {
    const result = await service.update(id, data)
    if (result) {
      const idx = dataSources.value.findIndex(d => d.id === id)
      if (idx >= 0) Object.assign(dataSources.value[idx], result)
    }
    return result
  }

  async function remove(id: string): Promise<boolean> {
    const ok = await service.remove(id)
    if (ok) {
      dataSources.value = dataSources.value.filter(d => d.id !== id)
    }
    return ok
  }

  async function testConnection(id: string) {
    return service.testConnection(id)
  }

  async function startSource(id: string) {
    const result = await service.startSource(id)
    if (result.ok) {
      const item = dataSources.value.find(d => d.id === id)
      if (item) {
        item.enabled = true
        item.onlineStatus = 'online'
        item.status = 'running'
      }
    }
    return result
  }

  async function stopSource(id: string) {
    const result = await service.stopSource(id)
    if (result.ok) {
      const item = dataSources.value.find(d => d.id === id)
      if (item) {
        item.enabled = false
        item.onlineStatus = 'offline'
        item.status = 'idle'
      }
    }
    return result
  }

  async function batchEnable(ids: string[]) {
    await service.batchEnable(ids)
    for (const id of ids) {
      const item = dataSources.value.find(d => d.id === id)
      if (item) {
        item.enabled = true
        item.onlineStatus = 'online'
        item.status = 'running'
      }
    }
  }

  async function batchDisable(ids: string[]) {
    await service.batchDisable(ids)
    for (const id of ids) {
      const item = dataSources.value.find(d => d.id === id)
      if (item) {
        item.enabled = false
        item.onlineStatus = 'offline'
        item.status = 'idle'
      }
    }
  }

  return {
    dataSources, loading, cameras, streams, activeSources,
    fetchAll, create, update, remove, testConnection, startSource, stopSource, batchEnable, batchDisable,
  }
})
