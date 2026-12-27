<script setup lang="ts">
import { computed, ref } from 'vue'
import { useElementSize } from '../composables/useElementSize'
import type { ChartSeries, TimeFormat } from '../types'
import { resolveColor } from '../utils/color'
import { formatTime, toDate } from '../utils/format'
import { formatNumber, niceScale } from '../utils/math'

const props = withDefaults(
  defineProps<{
    /** Shared x positions (evenly spaced, e.g. hourly timestamps) */
    times: readonly (string | number)[]
    series: readonly ChartSeries[]
    height?: number
    unit?: string
    rightUnit?: string
    decimals?: number
    timeFormat?: TimeFormat
    yMin?: number | null
    yMax?: number | null
    rightMin?: number | null
    rightMax?: number | null
    /** Vertical marker (e.g. now) */
    marker?: string | number | null
    label?: string
    locale?: string
    timeZone?: string
  }>(),
  {
    height: 200,
    unit: '',
    rightUnit: '',
    decimals: 1,
    timeFormat: 'hour',
    yMin: null,
    yMax: null,
    rightMin: null,
    rightMax: null,
    marker: null,
    label: 'Chart',
    locale: undefined,
    timeZone: undefined,
  },
)

const root = ref<HTMLElement | null>(null)
const { width } = useElementSize(root, { width: 600, height: 200 })
const hover = ref<number | null>(null)

const hasRight = computed(() => props.series.some((s) => s.axis === 'right'))
const pad = computed(() => ({ left: 40, right: hasRight.value ? 40 : 12, top: 10, bottom: 22 }))
const plotW = computed(() => Math.max(10, width.value - pad.value.left - pad.value.right))
const plotH = computed(() => Math.max(10, props.height - pad.value.top - pad.value.bottom))
const n = computed(() => props.times.length)
const step = computed(() => (n.value > 1 ? plotW.value / (n.value - 1) : plotW.value))
const hasBars = computed(() => props.series.some((s) => s.type === 'bar'))
// Bars need half a step of room on both ends
const inset = computed(() => (hasBars.value ? step.value / 2 : 0))
const xAt = (i: number) =>
  pad.value.left + inset.value + (n.value > 1 ? (i / (n.value - 1)) * (plotW.value - 2 * inset.value) : plotW.value / 2)

function scale(axis: 'left' | 'right', min: number | null, max: number | null) {
  const values = props.series
    .filter((s) => (s.axis ?? 'left') === axis)
    .flatMap((s) => s.values.filter((v): v is number => v !== null && Number.isFinite(v)))
  const bars = props.series.some((s) => (s.axis ?? 'left') === axis && s.type === 'bar')
  let lo = min ?? (values.length ? Math.min(...values) : 0)
  let hi = max ?? (values.length ? Math.max(...values) : 1)
  if (bars && min === null) lo = Math.min(0, lo)
  if (hi <= lo) hi = lo + 1
  const nice = niceScale(lo, hi, 5)
  return { min: min ?? nice.min, max: max ?? nice.max, ticks: nice.ticks.filter((t) => t >= (min ?? nice.min) && t <= (max ?? nice.max)) }
}
const left = computed(() => scale('left', props.yMin, props.yMax))
const right = computed(() => scale('right', props.rightMin, props.rightMax))
const yAt = (v: number, axis: 'left' | 'right' = 'left') => {
  const s = axis === 'right' ? right.value : left.value
  return pad.value.top + plotH.value - ((v - s.min) / (s.max - s.min)) * plotH.value
}

const drawn = computed(() =>
  props.series.map((s, si) => {
    const axis = s.axis ?? 'left'
    const color = resolveColor(s.color ?? ['primary', 'warning', 'success', 'error', 'info'][si % 5])
    if (s.type === 'bar') {
      const barSeries = props.series.filter((x) => x.type === 'bar')
      const slot = barSeries.indexOf(s)
      const bw = Math.max(1, (step.value * 0.7) / barSeries.length)
      const base = yAt(Math.max(0, (axis === 'right' ? right : left).value.min), axis)
      const bars = s.values.flatMap((v, i) =>
        v === null || !Number.isFinite(v)
          ? []
          : [{ x: xAt(i) - (bw * barSeries.length) / 2 + slot * bw, y: Math.min(yAt(v, axis), base), h: Math.abs(base - yAt(v, axis)), w: bw }],
      )
      return { name: s.name, color, type: 'bar' as const, bars, path: '', area: '', dashed: false }
    }
    // Lines break at missing values
    let path = ''
    let open = false
    s.values.forEach((v, i) => {
      if (v === null || !Number.isFinite(v)) {
        open = false
        return
      }
      path += `${open ? 'L' : 'M'}${xAt(i).toFixed(1)} ${yAt(v, axis).toFixed(1)} `
      open = true
    })
    const valid = s.values.map((v, i) => ({ v, i })).filter((p) => p.v !== null && Number.isFinite(p.v))
    const bottom = pad.value.top + plotH.value
    const area =
      s.type === 'area' && valid.length > 1
        ? `${path}L${xAt(valid.at(-1)!.i).toFixed(1)} ${bottom} L${xAt(valid[0]!.i).toFixed(1)} ${bottom} Z`
        : ''
    return { name: s.name, color, type: s.type ?? 'line', bars: [], path: path.trim(), area, dashed: !!s.dashed }
  }),
)

const xTicks = computed(() => {
  if (n.value === 0) return []
  const count = Math.max(2, Math.min(8, Math.floor(plotW.value / 80)))
  const every = Math.max(1, Math.ceil(n.value / count))
  return props.times
    .map((t, i) => ({ i, text: formatTime(t, props.timeFormat, props.locale, props.timeZone) }))
    .filter((t) => t.i % every === 0)
})
// Faint separators at local midnight for hourly data
const midnights = computed(() =>
  props.timeFormat === 'hour' ? props.times.flatMap((t, i) => (i > 0 && toDate(t).getHours() === 0 ? [xAt(i)] : [])) : [],
)
const markerX = computed(() => {
  if (props.marker === null || n.value < 2) return null
  const target = toDate(props.marker).getTime()
  const first = toDate(props.times[0]!).getTime()
  const last = toDate(props.times[n.value - 1]!).getTime()
  if (!(target >= first && target <= last)) return null
  return xAt(((target - first) / (last - first)) * (n.value - 1))
})

function onMove(event: PointerEvent): void {
  const svg = event.currentTarget as SVGSVGElement
  const box = svg.getBoundingClientRect()
  const x = event.clientX - box.left
  const usable = plotW.value - 2 * inset.value
  const i = Math.round(((x - pad.value.left - inset.value) / Math.max(1, usable)) * (n.value - 1))
  hover.value = i >= 0 && i < n.value ? i : null
}
const tooltip = computed(() => {
  const i = hover.value
  if (i === null) return null
  return {
    x: xAt(i),
    time: formatTime(props.times[i]!, props.timeFormat === 'hour' ? 'datetime' : props.timeFormat, props.locale, props.timeZone),
    rows: props.series.map((s, si) => ({
      name: s.name,
      color: drawn.value[si]!.color,
      value: s.values[i],
      unit: s.axis === 'right' ? props.rightUnit : props.unit,
    })),
  }
})
const fmt = (v: number | null | undefined) => (v === null || v === undefined ? '–' : formatNumber(v, props.decimals, props.locale))
const summary = computed(() => {
  const parts = props.series.map((s) => {
    const vals = s.values.filter((v): v is number => v !== null && Number.isFinite(v))
    return vals.length ? `${s.name} ${fmt(Math.min(...vals))} to ${fmt(Math.max(...vals))}` : `${s.name} no data`
  })
  return `${props.label}: ${parts.join('; ')}`
})
</script>

<template>
  <div ref="root" class="tsc" role="img" :aria-label="summary">
    <svg :width="width" :height="height" class="tsc__svg" @pointermove="onMove" @pointerleave="hover = null">
      <g class="tsc__grid">
        <line v-for="t in left.ticks" :key="`g${t}`" :x1="pad.left" :x2="pad.left + plotW" :y1="yAt(t)" :y2="yAt(t)" />
        <line v-for="x in midnights" :key="`m${x}`" :x1="x" :x2="x" :y1="pad.top" :y2="pad.top + plotH" class="tsc__midnight" />
      </g>
      <g class="tsc__axis">
        <text v-for="t in left.ticks" :key="`l${t}`" :x="pad.left - 6" :y="yAt(t)" text-anchor="end" dominant-baseline="middle">
          {{ formatNumber(t, Number.isInteger(t) ? 0 : 1, locale) }}
        </text>
        <template v-if="hasRight">
          <text
            v-for="t in right.ticks"
            :key="`r${t}`"
            :x="pad.left + plotW + 6"
            :y="yAt(t, 'right')"
            dominant-baseline="middle"
          >
            {{ formatNumber(t, Number.isInteger(t) ? 0 : 1, locale) }}
          </text>
        </template>
        <text v-for="t in xTicks" :key="`x${t.i}`" :x="xAt(t.i)" :y="height - 6" text-anchor="middle">{{ t.text }}</text>
      </g>
      <g v-for="(s, si) in drawn" :key="si">
        <rect v-for="(b, bi) in s.bars" :key="bi" :x="b.x" :y="b.y" :width="b.w" :height="b.h" :fill="s.color" opacity="0.75" />
        <path v-if="s.area" :d="s.area" :fill="s.color" opacity="0.15" />
        <path
          v-if="s.path"
          :d="s.path"
          fill="none"
          :stroke="s.color"
          stroke-width="1.75"
          :stroke-dasharray="s.dashed ? '4 3' : undefined"
          class="tsc__line"
        />
      </g>
      <line v-if="markerX !== null" :x1="markerX" :x2="markerX" :y1="pad.top" :y2="pad.top + plotH" class="tsc__marker" />
      <line v-if="tooltip" :x1="tooltip.x" :x2="tooltip.x" :y1="pad.top" :y2="pad.top + plotH" class="tsc__hover" />
    </svg>
    <div
      v-if="tooltip"
      class="tsc__tooltip"
      :style="{ left: `${Math.min(tooltip.x + 8, width - 150)}px` }"
      data-testid="chart-tooltip"
    >
      <div class="tsc__tooltip-time">{{ tooltip.time }}</div>
      <div v-for="r in tooltip.rows" :key="r.name" class="tsc__tooltip-row">
        <span class="tsc__swatch" :style="{ background: r.color }" />{{ r.name }}
        <strong>{{ fmt(r.value) }} {{ r.unit }}</strong>
      </div>
    </div>
    <div v-if="series.length > 1" class="tsc__legend">
      <span v-for="s in drawn" :key="s.name"><span class="tsc__swatch" :style="{ background: s.color }" />{{ s.name }}</span>
    </div>
  </div>
</template>

<style scoped>
.tsc {
  position: relative;
  width: 100%;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.tsc__svg {
  display: block;
  touch-action: pan-y;
}
.tsc__grid line {
  stroke: rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
.tsc__midnight {
  stroke-dasharray: 2 3;
}
.tsc__axis text {
  font-size: 10px;
  fill: currentColor;
  opacity: 0.6;
  font-variant-numeric: tabular-nums;
}
.tsc__marker {
  stroke: rgb(var(--v-theme-error, 176, 0, 32));
  stroke-width: 1;
  stroke-dasharray: 3 2;
}
.tsc__hover {
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.35);
}
.tsc__tooltip {
  position: absolute;
  top: 4px;
  min-width: 140px;
  padding: 6px 8px;
  font-size: 0.75rem;
  pointer-events: none;
  background: rgb(var(--v-theme-surface, 255, 255, 255));
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
  border-radius: 4px;
  font-variant-numeric: tabular-nums;
}
.tsc__tooltip-time {
  margin-bottom: 2px;
  opacity: 0.65;
}
.tsc__tooltip-row {
  display: flex;
  align-items: center;
  gap: 4px;
}
.tsc__tooltip-row strong {
  margin-left: auto;
  font-weight: 600;
}
.tsc__legend {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  font-size: 0.75rem;
  opacity: 0.8;
}
.tsc__swatch {
  display: inline-block;
  width: 10px;
  height: 10px;
  margin-right: 4px;
  border-radius: 2px;
  vertical-align: -1px;
}
</style>
