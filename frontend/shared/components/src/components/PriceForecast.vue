<script setup lang="ts">
import { computed } from 'vue'
import type { PricePoint } from '../types'
import { formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    prices: PricePoint[]
    unit?: string
    decimals?: number
    /** Length of the cheapest consecutive window to highlight (hours) */
    windowHours?: number
    /** Reference time for the current interval (ISO, default: now) */
    now?: string | null
    height?: number
    locale?: string
    labels?: Partial<{ cheapest: string; average: string; now: string }>
  }>(),
  { unit: 'Rp./kWh', decimals: 1, windowHours: 3, now: null, height: 140, locale: undefined, labels: () => ({}) },
)

const t = computed(() => ({ cheapest: 'Cheapest window', average: 'avg.', now: 'now', ...props.labels }))

const points = computed(() =>
  props.prices.map((p) => ({ ...p, time: Date.parse(p.start) })).filter((p) => Number.isFinite(p.time) && Number.isFinite(p.price)),
)
const maxPrice = computed(() => Math.max(0, ...points.value.map((p) => p.price)))
const minPrice = computed(() => Math.min(0, ...points.value.map((p) => p.price)))

/** Start index of the cheapest window (lowest sum over windowHours consecutive intervals). */
const cheapest = computed(() => {
  const n = props.windowHours
  const list = points.value
  if (n < 1 || list.length < n) return null
  let best = { index: 0, sum: Number.POSITIVE_INFINITY }
  for (let i = 0; i + n <= list.length; i++) {
    const sum = list.slice(i, i + n).reduce((acc, p) => acc + p.price, 0)
    if (sum < best.sum) best = { index: i, sum }
  }
  return { start: best.index, end: best.index + n - 1, average: best.sum / n }
})

const nowTime = computed(() => (props.now ? Date.parse(props.now) : Date.now()))
const currentIndex = computed(() => {
  const list = points.value
  for (let i = list.length - 1; i >= 0; i--) if (list[i]!.time <= nowTime.value) return i
  return -1
})

const hourFmt = computed(() => new Intl.DateTimeFormat(props.locale, { hour: '2-digit', minute: '2-digit' }))
const range = computed(() => {
  const c = cheapest.value
  if (!c) return ''
  const end = points.value[c.end]!.time + 3_600_000
  return `${hourFmt.value.format(points.value[c.start]!.time)}–${hourFmt.value.format(end)}`
})

const span = computed(() => Math.max(1e-9, maxPrice.value - minPrice.value))
const barStyle = (price: number) => {
  const zero = (maxPrice.value / span.value) * 100
  const size = (Math.abs(price) / span.value) * 100
  return price >= 0 ? { bottom: `${100 - zero}%`, height: `${size}%` } : { top: `${zero}%`, height: `${size}%` }
}
const inWindow = (i: number) => cheapest.value !== null && i >= cheapest.value.start && i <= cheapest.value.end
</script>

<template>
  <div class="prices">
    <div v-if="cheapest" class="prices__summary" data-testid="price-window">
      {{ t.cheapest }} <strong>{{ range }}</strong>
      <span class="prices__muted">· {{ t.average }} {{ formatNumber(cheapest.average, decimals, locale) }} {{ unit }}</span>
    </div>
    <div class="prices__chart" :style="{ height: `${height}px` }" role="list">
      <div
        v-for="(p, i) in points"
        :key="p.start"
        class="prices__slot"
        role="listitem"
        :title="`${hourFmt.format(p.time)}: ${formatNumber(p.price, decimals, locale)} ${unit}`"
        :aria-label="`${hourFmt.format(p.time)}: ${formatNumber(p.price, decimals, locale)} ${unit}`"
      >
        <span
          class="prices__bar"
          :class="{ 'prices__bar--window': inWindow(i), 'prices__bar--now': i === currentIndex }"
          :style="barStyle(p.price)"
        />
      </div>
    </div>
    <div class="prices__axis">
      <span v-for="(p, i) in points" :key="p.start" class="prices__tick">
        {{ i % 6 === 0 ? hourFmt.format(p.time) : '' }}
      </span>
    </div>
  </div>
</template>

<style scoped>
.prices {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 280px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.prices__summary {
  font-size: 0.8125rem;
}
.prices__muted {
  opacity: 0.6;
}
.prices__chart {
  display: flex;
  gap: 2px;
  border-bottom: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
.prices__slot {
  position: relative;
  flex: 1 1 0;
}
.prices__bar {
  position: absolute;
  left: 0;
  right: 0;
  border-radius: 1px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.25);
}
.prices__bar--window {
  background: rgb(var(--v-theme-success, 76, 175, 80));
}
.prices__bar--now {
  box-shadow: inset 0 0 0 2px rgb(var(--v-theme-primary, 25, 118, 210));
}
.prices__axis {
  display: flex;
  gap: 2px;
  font-size: 0.6875rem;
  opacity: 0.6;
}
.prices__tick {
  flex: 1 1 0;
  white-space: nowrap;
  overflow: visible;
}
</style>
