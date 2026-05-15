import { ref, watch, onUnmounted } from 'vue'

function easeOutCubic(t: number): number {
  return 1 - Math.pow(1 - t, 3)
}

export function useCountUp(duration = 300) {
  const displayValue = ref(0)
  const targetValue = ref(0)
  let raf = 0
  let startVal = 0
  let startTime = 0

  function animate() {
    const elapsed = Date.now() - startTime
    const progress = Math.min(elapsed / duration, 1)
    const eased = easeOutCubic(progress)
    const current = startVal + (targetValue.value - startVal) * eased
    displayValue.value = Number.isInteger(targetValue.value)
      ? Math.round(current)
      : current
    if (progress < 1) {
      raf = requestAnimationFrame(animate)
    }
  }

  function setValue(val: number) {
    if (raf) cancelAnimationFrame(raf)
    startVal = displayValue.value
    startTime = Date.now()
    targetValue.value = val
    raf = requestAnimationFrame(animate)
  }

  function reset(val: number) {
    if (raf) cancelAnimationFrame(raf)
    displayValue.value = val
    targetValue.value = val
  }

  onUnmounted(() => {
    if (raf) cancelAnimationFrame(raf)
  })

  return { displayValue, setValue, reset }
}
