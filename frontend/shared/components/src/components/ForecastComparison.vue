<script setup lang="ts">
import { computed } from 'vue'
import type { ComparisonSeries } from '../types'
import { toDate } from '../utils/format'
import { formatNumber } from '../utils/math'
import TimeSeriesChart from './TimeSeriesChart.vue'

type Metric = 'temperature' | 'precipitation' | 'windSpeed'

const props = withDefaults(
  defineProps<{
    sources: readonly ComparisonSeries[]
    metric?: Metric
    units?: Partial<Record<Metric, string>>
    height?: number
    locale?: string
    timeZone?: string
    labels?: Partial<{ title: string; spread: string; single: string }>
  }>(),
  { metric: 'temperature', units: () => ({}), height: 200, locale: undefined, timeZone: undefined, labels: () => ({}) },
)

const t = computed(() => ({
  title: 'Forecast comparison',
  spread: 'Largest difference',
  single: 'Only one provider available',
  ...props.labels,
}))
const unit = computed(() => ({ temperature: '°C', precipitation: 'mm', windSpeed: 'km/h', ...props.units })[props.metric])

// Align all providers on the union of their hourly timestamps
const times = computed(() => {
  const all = new Set<number>()
  for (const s of props.sources) for (const p of s.points) all.add(toDate(p.time).getTime())
  return [...all].sort((a, b) => a - b)
})
const series = computed(() =>
  props.sources.map((s, i) => {
    const byTime = new Map(s.points.map((p) => [toDate(p.time).getTime(), p[props.metric] ?? null]))
    return {
      name: s.name,
      values: times.value.map((time) => byTime.get(time) ?? null),
      color: ['primary', 'warning', 'success', 'error'][i % 4],
      type: props.metric === 'precipitation' ? ('bar' as const) : ('line' as const),
    }
  }),
)
const spread = computed(() => {
  if (series.value.length < 2) return null
  let max = 0
  times.value.forEach((_, i) => {
    const values = series.value.map((s) => s.values[i]).filter((v): v is number => v !== null)
    if (values.length > 1) max = Math.max(max, Math.max(...values) - Math.min(...values))
  })
  return max
})
</script>

<template>
  <div class="fcmp">
    <TimeSeriesChart
      :times="times"
      :series="series"
      :unit="unit"
      :height="height"
      :y-min="metric === 'temperature' ? null : 0"
      :label="t.title"
      :locale="locale"
      :time-zone="timeZone"
    />
    <p class="fcmp__note" data-testid="comparison-spread">
      <template v-if="spread === null">{{ t.single }}</template>
      <template v-else>{{ t.spread }}: {{ formatNumber(spread, 1, locale) }} {{ unit }}</template>
    </p>
  </div>
</template>

<style scoped>
.fcmp__note {
  margin: 4px 0 0;
  font-size: 0.75rem;
  opacity: 0.7;
}
</style>
