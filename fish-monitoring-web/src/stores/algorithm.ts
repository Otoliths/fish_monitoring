import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { AlgorithmMeta } from '../types/algorithm'
import { useAlgorithmService } from '../services/algorithmService'

export const useAlgorithmStore = defineStore('algorithm', () => {
  const algorithms = ref<AlgorithmMeta[]>([])
  const loading = ref(false)

  const service = useAlgorithmService()

  async function fetchAll() {
    loading.value = true
    try {
      algorithms.value = await service.getList()
    } finally {
      loading.value = false
    }
  }

  async function importAlgorithm(form: any): Promise<AlgorithmMeta> {
    const algo = await service.importAlgorithm(form)
    algorithms.value.push(algo)
    return algo
  }

  async function remove(id: string): Promise<boolean> {
    const ok = await service.remove(id)
    if (ok) {
      algorithms.value = algorithms.value.filter(a => a.id !== id)
    }
    return ok
  }

  return { algorithms, loading, fetchAll, importAlgorithm, remove }
})
