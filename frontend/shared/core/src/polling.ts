import { onBeforeUnmount, onMounted } from 'vue'

/**
 * Runs `task` immediately and then every `intervalMs` while the component is
 * mounted. Pauses while the tab is hidden; overlapping runs are skipped.
 */
export function usePolling(task: () => Promise<unknown>, intervalMs: number): { refresh: () => Promise<void> } {
  let timer: ReturnType<typeof setInterval> | null = null
  let running = false

  async function refresh(): Promise<void> {
    if (running) return
    running = true
    try {
      await task()
    } finally {
      running = false
    }
  }
  function start(): void {
    stop()
    timer = setInterval(() => {
      if (typeof document === 'undefined' || document.visibilityState !== 'hidden') void refresh()
    }, intervalMs)
  }
  function stop(): void {
    if (timer) clearInterval(timer)
    timer = null
  }
  function onVisibility(): void {
    if (document.visibilityState === 'visible') void refresh()
  }

  onMounted(() => {
    void refresh()
    start()
    document.addEventListener('visibilitychange', onVisibility)
  })
  onBeforeUnmount(() => {
    stop()
    document.removeEventListener('visibilitychange', onVisibility)
  })
  return { refresh }
}
