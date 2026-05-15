import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useAppStore = defineStore('app', () => {
  const sidebarHidden = ref(false)

  function toggleSidebar() {
    sidebarHidden.value = !sidebarHidden.value
  }

  function setSidebarHidden(val: boolean) {
    sidebarHidden.value = val
  }

  return { sidebarHidden, toggleSidebar, setSidebarHidden }
})
