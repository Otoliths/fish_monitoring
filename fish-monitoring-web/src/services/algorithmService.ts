import { ref } from 'vue'
import type { AlgorithmMeta, AlgorithmValidationResult, AlgorithmImportForm, PackageFile, ValidationItem } from '../types/algorithm'

const USE_MOCK = false

function delay<T>(data: T, ms = 400): Promise<T> {
  return new Promise(resolve => setTimeout(() => resolve(data), ms))
}

export function useAlgorithmService() {
  const loading = ref(false)

  async function getList(): Promise<AlgorithmMeta[]> {
    loading.value = true
    try {
      const res = await fetch('/api/algorithms')
      if (!res.ok) throw new Error('Failed to fetch')
      return await res.json()
    } finally {
      loading.value = false
    }
  }

  async function getById(id: string): Promise<AlgorithmMeta | null> {
    const res = await fetch(`/api/algorithms/${id}`)
    if (!res.ok) return null
    return await res.json()
  }

  async function importAlgorithm(form: AlgorithmImportForm): Promise<AlgorithmMeta> {
    const fd = new FormData()
    fd.append('name', form.name)
    fd.append('displayName', form.displayName)
    fd.append('category', form.category)
    fd.append('description', form.description)
    fd.append('version', form.version)
    fd.append('framework', form.framework)
    fd.append('modelFormat', form.modelFormat)
    fd.append('importMode', form.importMode)
    if (form.file) fd.append('file', form.file)
    if (form.serverPath) fd.append('serverPath', form.serverPath)
    const res = await fetch('/api/algorithms/import', { method: 'POST', body: fd })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || 'Import failed')
    }
    return await res.json()
  }

  async function validatePackage(file: File): Promise<AlgorithmValidationResult> {
    if (USE_MOCK) {
      await delay(null, 1000)
      const ext = file.name.split('.').pop()?.toLowerCase()
      if (ext !== 'zip') {
        return {
          valid: false,
          errors: [{ path: file.name, message: '仅支持 .zip 格式的算法包', severity: 'error' }],
          warnings: [],
          files: [{ name: file.name, size: file.size, type: 'other', status: 'invalid' }],
        }
      }
      const files: PackageFile[] = [
        { name: 'model.engine', size: 24000000, type: 'model', status: 'ok' },
        { name: 'config.yaml', size: 737, type: 'config', status: 'ok' },
      ]
      return { valid: true, errors: [], warnings: [], files }
    }
    const fd = new FormData()
    fd.append('file', file)
    const res = await fetch('/api/algorithms/validate', { method: 'POST', body: fd })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || 'Validation failed')
    }
    return await res.json()
  }

  async function remove(id: string): Promise<boolean> {
    if (USE_MOCK) {
      return await delay(true, 200)
    }
    const res = await fetch(`/api/algorithms/${id}`, { method: 'DELETE' })
    return res.ok
  }

  return { loading, getList, getById, importAlgorithm, validatePackage, remove }
}
