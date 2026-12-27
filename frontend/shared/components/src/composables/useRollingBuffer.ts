import { shallowRef, type ShallowRef } from 'vue'

export interface RollingBuffer {
  values: ShallowRef<readonly number[]>
  push: (value: number) => void
  clear: () => void
}

/** Fixed-capacity FIFO buffer for streaming values (e.g. realtime trends). */
export function useRollingBuffer(capacity: number): RollingBuffer {
  if (!Number.isInteger(capacity) || capacity < 1) throw new RangeError('capacity must be a positive integer')
  const values = shallowRef<readonly number[]>([])

  return {
    values,
    push(value: number) {
      const next = values.value.length >= capacity ? values.value.slice(1) : values.value.slice()
      next.push(value)
      values.value = next
    },
    clear() {
      values.value = []
    },
  }
}
