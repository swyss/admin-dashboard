<script setup lang="ts">
import { computed } from 'vue'
import type { HourlyWeatherPoint } from '../types'
import TimeSeriesChart from './TimeSeriesChart.vue'

const props = withDefaults(
  defineProps<{
    hours: readonly HourlyWeatherPoint[]
    height?: number
    locale?: string
    timeZone?: string
    labels?: Partial<{ amount: string; probability: string; title: string }>
  }>(),
  { height: 180, locale: undefined, timeZone: undefined, labels: () => ({}) },
)

const t = computed(() => ({ amount: 'Precipitation', probability: 'Probability', title: 'Precipitation', ...props.labels }))
const series = computed(() => [
  { name: t.value.amount, values: props.hours.map((h) => h.precipitation ?? null), color: 'info', type: 'bar' as const },
  {
    name: t.value.probability,
    values: props.hours.map((h) => h.precipitationProbability ?? null),
    color: 'secondary',
    axis: 'right' as const,
  },
])
// Keep small amounts readable: at least 2 mm on the axis
const yMax = computed(() => Math.max(2, ...props.hours.map((h) => h.precipitation ?? 0)))
</script>

<template>
  <TimeSeriesChart
    :times="hours.map((h) => h.time)"
    :series="series"
    unit="mm"
    right-unit="%"
    :y-min="0"
    :y-max="yMax"
    :right-min="0"
    :right-max="100"
    :height="height"
    :label="t.title"
    :locale="locale"
    :time-zone="timeZone"
  />
</template>
