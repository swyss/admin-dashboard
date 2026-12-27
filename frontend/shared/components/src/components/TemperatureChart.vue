<script setup lang="ts">
import { computed } from 'vue'
import type { HourlyWeatherPoint } from '../types'
import TimeSeriesChart from './TimeSeriesChart.vue'

const props = withDefaults(
  defineProps<{
    hours: readonly HourlyWeatherPoint[]
    unit?: string
    height?: number
    showApparent?: boolean
    marker?: string | number | null
    locale?: string
    timeZone?: string
    labels?: Partial<{ temperature: string; apparent: string; title: string }>
  }>(),
  { unit: '°C', height: 200, showApparent: true, marker: null, locale: undefined, timeZone: undefined, labels: () => ({}) },
)

const t = computed(() => ({ temperature: 'Temperature', apparent: 'Feels like', title: 'Temperature', ...props.labels }))
const series = computed(() => [
  { name: t.value.temperature, values: props.hours.map((h) => h.temperature ?? null), color: 'error', type: 'area' as const },
  ...(props.showApparent
    ? [{ name: t.value.apparent, values: props.hours.map((h) => h.apparentTemperature ?? null), color: 'info', dashed: true }]
    : []),
])
</script>

<template>
  <TimeSeriesChart
    :times="hours.map((h) => h.time)"
    :series="series"
    :unit="unit"
    :height="height"
    :marker="marker"
    :label="t.title"
    :locale="locale"
    :time-zone="timeZone"
  />
</template>
