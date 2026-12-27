<script setup lang="ts">
import { computed } from 'vue'
import { pressureTendency } from '../utils/environment'
import { describeArc, formatNumber, polarToCartesian } from '../utils/math'

const props = withDefaults(
  defineProps<{
    /** Sea level pressure in hPa */
    value: number | null
    /** Change over the last (or next) three hours, hPa */
    change?: number | null
    min?: number
    max?: number
    size?: number
    locale?: string
    labels?: Partial<{ rising: string; falling: string; steady: string; low: string; high: string }>
  }>(),
  { change: null, min: 960, max: 1050, size: 180, locale: undefined, labels: () => ({}) },
)

const t = computed(() => ({ rising: 'Rising', falling: 'Falling', steady: 'Steady', low: 'Low', high: 'High', ...props.labels }))
const START = -120
const END = 120
const angle = computed(() => {
  if (props.value === null) return null
  const f = Math.min(1, Math.max(0, (props.value - props.min) / (props.max - props.min)))
  return START + f * (END - START)
})
const tendency = computed(() => pressureTendency(props.change))
const marker = computed(() => (angle.value === null ? null : polarToCartesian(50, 50, 40, angle.value)))
const arrow = computed(() => ({ rising: '▲', falling: '▼', steady: '▶' })[tendency.value ?? 'steady'])
</script>

<template>
  <figure class="baro" role="img" :aria-label="`${value ?? '–'} hPa ${tendency ? t[tendency] : ''}`.trim()">
    <svg viewBox="0 0 100 80" :width="size" :height="size * 0.8">
      <path :d="describeArc(50, 50, 40, START, END)" class="baro__track" />
      <path v-if="angle !== null" :d="describeArc(50, 50, 40, START, angle)" class="baro__fill" />
      <circle v-if="marker" :cx="marker.x" :cy="marker.y" r="3.5" class="baro__marker" />
      <text x="50" y="50" text-anchor="middle" class="baro__value">{{ value === null ? '–' : formatNumber(value, 0, locale) }}</text>
      <text x="50" y="60" text-anchor="middle" class="baro__unit">hPa</text>
      <text x="14" y="78" text-anchor="middle" class="baro__end">{{ t.low }}</text>
      <text x="86" y="78" text-anchor="middle" class="baro__end">{{ t.high }}</text>
    </svg>
    <figcaption v-if="tendency" class="baro__tendency" :class="`baro__tendency--${tendency}`" data-testid="baro-tendency">
      <span aria-hidden="true">{{ arrow }}</span> {{ t[tendency] }}
      <template v-if="change !== null">({{ change > 0 ? '+' : '' }}{{ formatNumber(change, 1, locale) }} hPa / 3 h)</template>
    </figcaption>
  </figure>
</template>

<style scoped>
.baro {
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  margin: 0;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.baro__track {
  fill: none;
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.1);
  stroke-width: 6;
}
.baro__fill {
  fill: none;
  stroke: rgb(var(--v-theme-primary, 25, 118, 210));
  stroke-width: 6;
}
.baro__marker {
  fill: rgb(var(--v-theme-surface, 255, 255, 255));
  stroke: rgb(var(--v-theme-primary, 25, 118, 210));
  stroke-width: 2;
}
.baro__value {
  font-size: 16px;
  font-weight: 600;
  fill: currentColor;
  font-variant-numeric: tabular-nums;
}
.baro__unit,
.baro__end {
  font-size: 7px;
  fill: currentColor;
  opacity: 0.6;
}
.baro__tendency {
  font-size: 0.8125rem;
  font-variant-numeric: tabular-nums;
}
.baro__tendency--rising {
  color: rgb(var(--v-theme-success, 76, 175, 80));
}
.baro__tendency--falling {
  color: rgb(var(--v-theme-warning, 251, 140, 0));
}
</style>
