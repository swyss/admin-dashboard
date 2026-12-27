<script setup lang="ts">
import { computed } from 'vue'
import type { TrendSeries } from '../types'
import { resolveColor } from '../utils/color'
import { formatNumber, linearTicks, niceScale } from '../utils/math'

const props = withDefaults(
  defineProps<{
    series: TrendSeries[]
    capacity?: number
    min?: number | null
    max?: number | null
    unit?: string
    height?: number
    decimals?: number
    showLegend?: boolean
    label?: string
  }>(),
  {
    capacity: 60,
    min: null,
    max: null,
    unit: '',
    height: 180,
    decimals: 1,
    showLegend: true,
    label: 'Trend',
  },
)

const PALETTE = ['primary', 'error', 'success', 'warning', 'info', 'secondary']
const W = 1000 // virtual width; stretched with preserveAspectRatio="none"
const H = 100

const visible = computed(() =>
  props.series.map((s, i) => ({
    name: s.name,
    color: resolveColor(s.color ?? PALETTE[i % PALETTE.length]),
    values: s.values.slice(-props.capacity),
  })),
)

const range = computed(() => {
  const all = visible.value.flatMap((s) => s.values)
  const lo = props.min ?? (all.length ? Math.min(...all) : 0)
  const hi = props.max ?? (all.length ? Math.max(...all) : 1)
  // Auto-ranged axes snap to round numbers; explicit bounds are kept as given.
  const nice = niceScale(lo, hi === lo ? lo + 1 : hi, 5)
  return { lo: props.min ?? nice.min, hi: props.max ?? nice.max, ticks: nice.ticks }
})

const toY = (v: number) => H - ((v - range.value.lo) / (range.value.hi - range.value.lo)) * H
const toX = (i: number) => (i / Math.max(1, props.capacity - 1)) * W

const paths = computed(() =>
  visible.value.map((s) => {
    // Right-align so newest sample is always at the right edge.
    const offset = props.capacity - s.values.length
    const points = s.values.map((v, i) => `${toX(i + offset).toFixed(1)},${toY(v).toFixed(2)}`).join(' ')
    const last = s.values.at(-1)
    return { ...s, points, last }
  }),
)

const yTicks = computed(() =>
  props.min === null && props.max === null ? range.value.ticks : linearTicks(range.value.lo, range.value.hi, 5),
)
</script>

<template>
  <figure class="trend" :aria-label="label">
    <div class="trend__plot" :style="{ height: `${height}px` }">
      <div class="trend__axis">
        <span v-for="t in yTicks" :key="t" :style="{ bottom: `${((t - range.lo) / (range.hi - range.lo)) * 100}%` }">
          {{ formatNumber(t, decimals) }}
        </span>
      </div>
      <svg class="trend__svg" :viewBox="`0 0 ${W} ${H}`" preserveAspectRatio="none" role="img" :aria-label="label">
        <line
          v-for="t in yTicks"
          :key="t"
          x1="0"
          :x2="W"
          :y1="toY(t)"
          :y2="toY(t)"
          class="trend__grid"
          vector-effect="non-scaling-stroke"
        />
        <polyline
          v-for="p in paths"
          :key="p.name"
          :points="p.points"
          :stroke="p.color"
          class="trend__line"
          vector-effect="non-scaling-stroke"
        />
      </svg>
    </div>
    <figcaption v-if="showLegend" class="trend__legend">
      <span v-for="p in paths" :key="p.name" class="trend__legend-item">
        <span class="trend__swatch" :style="{ background: p.color }" />
        {{ p.name }}
        <strong v-if="p.last !== undefined">{{ formatNumber(p.last, decimals) }} {{ unit }}</strong>
      </span>
    </figcaption>
  </figure>
</template>

<style scoped>
.trend {
  margin: 0;
  width: 100%;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.trend__plot {
  display: flex;
  gap: 6px;
  min-width: 0;
}
.trend__axis {
  position: relative;
  width: 44px;
  flex-shrink: 0;
  font-size: 10px;
  opacity: 0.6;
  text-align: right;
}
.trend__axis span {
  position: absolute;
  right: 0;
  transform: translateY(50%);
  font-variant-numeric: tabular-nums;
}
.trend__svg {
  /* min-width/width prevent the viewBox aspect ratio from widening the flex item */
  flex: 1 1 0;
  min-width: 0;
  width: 100%;
  height: 100%;
  overflow: visible;
}
.trend__grid {
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.1);
  stroke-width: 1;
}
.trend__line {
  fill: none;
  stroke-width: 2;
  stroke-linejoin: round;
}
.trend__legend {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  margin: 8px 0 0 50px;
  font-size: 0.8rem;
}
.trend__legend-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.trend__swatch {
  width: 12px;
  height: 3px;
  border-radius: 2px;
}
</style>
