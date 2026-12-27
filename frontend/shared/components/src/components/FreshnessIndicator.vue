<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

const props = withDefaults(
  defineProps<{
    /** Time of the last update: ISO string, epoch milliseconds or Date */
    timestamp: string | number | Date | null
    /** Seconds after which data counts as stale */
    staleAfter?: number
    /** Seconds after which the source counts as offline */
    offlineAfter?: number
    locale?: string
    labels?: Partial<{ live: string; stale: string; offline: string; never: string; updated: string }>
  }>(),
  { staleAfter: 10, offlineAfter: 60, locale: undefined, labels: () => ({}) },
)

const t = computed(() => ({
  live: 'Live',
  stale: 'Delayed',
  offline: 'No data',
  never: 'No data yet',
  updated: 'Updated',
  ...props.labels,
}))

// Re-evaluates the age every second
const now = ref(Date.now())
let timer: ReturnType<typeof setInterval> | undefined
onMounted(() => {
  timer = setInterval(() => (now.value = Date.now()), 1000)
})
onBeforeUnmount(() => clearInterval(timer))

const time = computed(() => {
  if (props.timestamp === null) return null
  const ms = props.timestamp instanceof Date ? props.timestamp.getTime() : typeof props.timestamp === 'number' ? props.timestamp : Date.parse(props.timestamp)
  return Number.isFinite(ms) ? ms : null
})
const ageSeconds = computed(() => (time.value === null ? null : Math.max(0, (now.value - time.value) / 1000)))
const state = computed(() => {
  if (ageSeconds.value === null) return 'offline'
  if (ageSeconds.value >= props.offlineAfter) return 'offline'
  return ageSeconds.value >= props.staleAfter ? 'stale' : 'live'
})

const relative = computed(() => {
  if (ageSeconds.value === null) return t.value.never
  const rtf = new Intl.RelativeTimeFormat(props.locale, { numeric: 'auto' })
  const s = Math.round(ageSeconds.value)
  if (s < 60) return rtf.format(-s, 'second')
  if (s < 3600) return rtf.format(-Math.round(s / 60), 'minute')
  if (s < 86400) return rtf.format(-Math.round(s / 3600), 'hour')
  return rtf.format(-Math.round(s / 86400), 'day')
})
const absolute = computed(() =>
  time.value === null ? '' : new Intl.DateTimeFormat(props.locale, { dateStyle: 'short', timeStyle: 'medium' }).format(time.value),
)
</script>

<template>
  <span class="freshness" :class="`freshness--${state}`" role="status" :title="absolute ? `${t.updated} ${absolute}` : undefined">
    <span class="freshness__dot" />
    <span class="freshness__state">{{ t[state] }}</span>
    <span v-if="ageSeconds !== null" class="freshness__age">· {{ relative }}</span>
  </span>
</template>

<style scoped>
.freshness {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 0.8125rem;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.freshness__dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}
.freshness--live .freshness__dot {
  background: rgb(var(--v-theme-success, 76, 175, 80));
}
.freshness--stale .freshness__dot {
  background: rgb(var(--v-theme-warning, 251, 140, 0));
}
.freshness--offline .freshness__dot {
  background: rgb(var(--v-theme-error, 176, 0, 32));
}
.freshness__age {
  opacity: 0.6;
  font-variant-numeric: tabular-nums;
}
</style>
