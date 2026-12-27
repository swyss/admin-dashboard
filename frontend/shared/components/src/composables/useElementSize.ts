import { onBeforeUnmount, onMounted, ref, type Ref } from 'vue'

/** Tracks the content box size of an element via ResizeObserver. */
export function useElementSize(target: Ref<HTMLElement | null>, fallback = { width: 600, height: 300 }) {
  const width = ref(fallback.width)
  const height = ref(fallback.height)
  let observer: ResizeObserver | null = null

  onMounted(() => {
    if (!target.value || typeof ResizeObserver === 'undefined') return
    observer = new ResizeObserver(([entry]) => {
      if (!entry) return
      const box = entry.contentRect
      if (box.width > 0) width.value = box.width
      if (box.height > 0) height.value = box.height
    })
    observer.observe(target.value)
  })
  onBeforeUnmount(() => observer?.disconnect())

  return { width, height }
}
