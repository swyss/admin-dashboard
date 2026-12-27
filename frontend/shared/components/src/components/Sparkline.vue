<script setup lang="ts">
import { computed } from 'vue'
import { resolveColor } from '../utils/color'
import { formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    values: readonly number[]
    width?: number
    height?: number
    color?: string
    /** Fill the area below the line */
    area?: boolean
    /** Marker on the last value */
    showLast?: boolean
    min?: number | null
    max?: number | null
    label?: string
  }>(),
  { width: 120, height: 32, color: 'primary', area: false, showLast: true, min: null, max: null, label: '' },
)

const PAD = 2
const finite = computed(() => props.values.filter(Number.isFinite))
const range = computed(() => {
  const lo = props.min ?? Math.min(...finite.value)
  const hi = props.max ?? Math.max(...finite.value)
  return hi > lo ? { lo, hi } : { lo: lo - 1, hi: hi + 1 }
})

const points = computed(() => {
  const n = props.values.length
  if (n < 2 || finite.value.length < 2) return []
  const { lo, hi } = range.value
  const w = props.width - PAD * 2
  const h = props.height - PAD * 2
  return props.values.map((v, i) => ({
    x: PAD + (i / (n - 1)) * w,
    y: PAD + h - ((Math.min(Math.max(v, lo), hi) - lo) / (hi - lo)) * h,
    valid: Number.isFinite(v),
  }))
})

const line = computed(() =>
  points.value
    .filter((p) => p.valid)
    .map((p, i) => `${i ? 'L' : 'M'}${p.x.toFixed(1)} ${p.y.toFixed(1)}`)
    .join(' '),
)
const areaPath = computed(() => {
  const valid = points.value.filter((p) => p.valid)
  if (valid.length < 2) return ''
  const bottom = props.height - PAD
  return `${line.value} L${valid.at(-1)!.x.toFixed(1)} ${bottom} L${valid[0]!.x.toFixed(1)} ${bottom} Z`
})
const last = computed(() => points.value.filter((p) => p.valid).at(-1) ?? null)
const stroke = computed(() => resolveColor(props.color))

const description = computed(() => {
  if (finite.value.length === 0) return `${props.label} no data`.trim()
  const lastValue = finite.value.at(-1)!
  return `${props.label} last ${formatNumber(lastValue)}, min ${formatNumber(Math.min(...finite.value))}, max ${formatNumber(Math.max(...finite.value))}`.trim()
})
</script>

<template>
  <svg class="sparkline" :width="width" :height="height" :viewBox="`0 0 ${width} ${height}`" role="img" :aria-label="description">
    <path v-if="area && areaPath" :d="areaPath" :fill="stroke" class="sparkline__area" />
    <path v-if="line" :d="line" :stroke="stroke" class="sparkline__line" />
    <circle v-if="showLast && last" :cx="last.x" :cy="last.y" r="2" :fill="stroke" />
  </svg>
</template>

<style scoped>
.sparkline {
  display: inline-block;
  vertical-align: middle;
  overflow: visible;
}
.sparkline__line {
  fill: none;
  stroke-width: 1.5;
  stroke-linejoin: round;
}
.sparkline__area {
  opacity: 0.12;
}
</style>
