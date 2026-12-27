import type { LoopUpdate, ProcessCommand, ProcessState } from '@app/api'
import { api, errorMessage } from '@app/core'
import { defineStore } from 'pinia'
import { ref } from 'vue'

/** Samples kept for the trend (one per poll, 1 s => 5 minutes) */
export const TREND_POINTS = 300

export interface TrendSample {
  time: number
  temperature: number
  level: number
  flow: number
}

export const useProcessStore = defineStore('process', () => {
  const state = ref<ProcessState | null>(null)
  const trend = ref<TrendSample[]>([])
  const busy = ref(false)
  const error = ref<string | null>(null)

  function fail(err: unknown): void {
    error.value = errorMessage(err)
  }

  function accept(next: ProcessState): void {
    state.value = next
    const e = next.equipment
    const sample = { time: Date.now(), temperature: e.reactor.temperature, level: e.reactor.level, flow: e.feedFlow.value }
    trend.value = [...trend.value.slice(-(TREND_POINTS - 1)), sample]
  }

  async function load(): Promise<void> {
    try {
      accept(await api<ProcessState>('/process'))
      error.value = null
    } catch (err) {
      fail(err)
    }
  }

  async function run<T>(task: () => Promise<T>): Promise<T | null> {
    busy.value = true
    try {
      const result = await task()
      error.value = null
      return result
    } catch (err) {
      fail(err)
      return null
    } finally {
      busy.value = false
    }
  }

  async function command(command: ProcessCommand): Promise<boolean> {
    const next = await run(() => api<ProcessState>('/process/command', { method: 'POST', body: { command } }))
    if (next) accept(next)
    return next !== null
  }

  async function updateLoop(tag: string, body: LoopUpdate): Promise<void> {
    const loop = await run(() => api<ProcessState['loops'][number]>(`/process/loops/${encodeURIComponent(tag)}`, { method: 'PUT', body }))
    if (loop && state.value) {
      state.value = { ...state.value, loops: state.value.loops.map((l) => (l.tag === loop.tag ? loop : l)) }
    }
  }

  async function bypass(id: string, bypassed: boolean): Promise<void> {
    const next = await run(() => api<ProcessState>(`/process/interlocks/${encodeURIComponent(id)}`, { method: 'PUT', body: { bypassed } }))
    if (next) accept(next)
  }

  return { state, trend, busy, error, load, command, updateLoop, bypass }
})
