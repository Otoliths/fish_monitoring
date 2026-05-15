import { ref } from 'vue'

const BASE_URL = ''

export function useApi() {
  const loading = ref(false)
  const error = ref<string | null>(null)

  async function get<T>(path: string, params?: Record<string, string>): Promise<T> {
    loading.value = true
    error.value = null
    try {
      const url = new URL(path, window.location.origin)
      if (params) {
        Object.entries(params).forEach(([k, v]) => url.searchParams.set(k, v))
      }
      const res = await fetch(url.toString())
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      return await res.json()
    } catch (e: any) {
      error.value = e.message
      throw e
    } finally {
      loading.value = false
    }
  }

  async function post<T>(path: string, body: any): Promise<T> {
    loading.value = true
    error.value = null
    try {
      const res = await fetch(`${BASE_URL}${path}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      })
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      return await res.json()
    } catch (e: any) {
      error.value = e.message
      throw e
    } finally {
      loading.value = false
    }
  }

  return { loading, error, get, post }
}
