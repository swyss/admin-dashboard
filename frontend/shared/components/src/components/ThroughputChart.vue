<script setup lang="ts">
import { computed } from 'vue'
import TimeSeriesChart from './TimeSeriesChart.vue'

const props = withDefaults(
  defineProps<{
    points: readonly { time: string; rxRate: number; txRate: number }[]
    height?: number
    locale?: string
    labels?: Partial<{ rx: string; tx: string; title: string }>
  }>(),
  { height: 180, locale: undefined, labels: () => ({}) },
)

const t = computed(() => ({ rx: 'Download', tx: 'Upload', title: 'Throughput', ...props.labels }))
// Bytes/s -> the largest fitting bit-rate unit for the whole series
const scale = computed(() => {
  const peak = Math.max(1, ...props.points.flatMap((p) => [p.rxRate, p.txRate])) * 8
  if (peak >= 1e9) return { factor: 8 / 1e9, unit: 'Gbit/s' }
  if (peak >= 1e6) return { factor: 8 / 1e6, unit: 'Mbit/s' }
  if (peak >= 1e3) return { factor: 8 / 1e3, unit: 'kbit/s' }
  return { factor: 8, unit: 'bit/s' }
})
const series = computed(() => [
  { name: t.value.rx, values: props.points.map((p) => p.rxRate * scale.value.factor), color: 'primary', type: 'area' as const },
  { name: t.value.tx, values: props.points.map((p) => p.txRate * scale.value.factor), color: 'warning' },
])
</script>

<template>
  <TimeSeriesChart
    :times="points.map((p) => p.time)"
    :series="series"
    :unit="scale.unit"
    :y-min="0"
    :height="height"
    time-format="time"
    :label="t.title"
    :locale="locale"
  />
</template>
