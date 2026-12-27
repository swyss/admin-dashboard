<script setup lang="ts">
import { computed } from 'vue'
import type { FlowDirection } from '../types'
import { clamp, formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    running?: boolean
    /** Belt speed */
    speed?: number
    maxSpeed?: number
    unit?: string
    /** Number of items on the belt (drawn up to 8) */
    items?: number
    jam?: boolean
    direction?: FlowDirection
    length?: number
    label?: string
    locale?: string
    labels?: Partial<Record<'running' | 'stopped' | 'jam' | 'items', string>>
  }>(),
  {
    running: false,
    speed: 0,
    maxSpeed: 2,
    unit: 'm/s',
    items: 3,
    jam: false,
    direction: 'forward',
    length: 320,
    label: '',
    locale: undefined,
    labels: () => ({}),
  },
)

const t = computed(() => ({ running: 'Running', stopped: 'Stopped', jam: 'Jam', items: 'Items', ...props.labels }))
const moving = computed(() => props.running && !props.jam && props.speed > 0)
const ratio = computed(() => clamp(props.maxSpeed > 0 ? props.speed / props.maxSpeed : 0, 0.05, 1))
const duration = computed(() => `${(6 / ratio.value).toFixed(2)}s`)
const rollerDuration = computed(() => `${(1.2 / ratio.value).toFixed(2)}s`)
const W = computed(() => props.length)
const rollers = computed(() => {
  const n = Math.max(3, Math.round(W.value / 60))
  return Array.from({ length: n }, (_, i) => 18 + (i * (W.value - 36)) / (n - 1))
})
// Items evenly spaced; with a jam they pile up at the outlet
const itemOffsets = computed(() => {
  const count = Math.min(8, Math.max(0, Math.round(props.items)))
  if (props.jam) return Array.from({ length: count }, (_, i) => W.value - 50 - i * 30)
  return Array.from({ length: count }, (_, i) => ((i + 0.5) * (W.value - 20)) / Math.max(count, 1))
})
const state = computed(() => (props.jam ? 'jam' : moving.value ? 'running' : 'stopped'))
</script>

<template>
  <figure
    class="conveyor"
    :class="[`conveyor--${state}`, { 'conveyor--reverse': direction === 'reverse' }]"
    role="img"
    :aria-label="`${label || 'Conveyor'}: ${t[state]}`"
    :style="{ '--conveyor-duration': duration, '--roller-duration': rollerDuration, '--conveyor-length': `${W}px` }"
  >
    <svg :viewBox="`0 0 ${W} 80`" :width="W" height="80">
      <g class="conveyor__items">
        <g v-for="(x, i) in itemOffsets" :key="i" class="conveyor__item" :style="{ '--item-x': `${x}px` }">
          <rect x="0" y="18" width="24" height="18" rx="2" />
        </g>
      </g>
      <rect x="6" y="38" :width="W - 12" height="24" rx="12" class="conveyor__belt" />
      <line x1="18" y1="38" :x2="W - 18" y2="38" class="conveyor__surface" />
      <g v-for="x in rollers" :key="x" class="conveyor__roller" :style="{ transformOrigin: `${x}px 50px` }">
        <circle :cx="x" cy="50" r="9" />
        <line :x1="x - 9" y1="50" :x2="x + 9" y2="50" />
      </g>
      <line :x1="W / 2" y1="62" :x2="W / 2" y2="78" class="conveyor__leg" />
    </svg>
    <figcaption class="conveyor__caption">
      <span v-if="label" class="conveyor__label">{{ label }}</span>
      <span class="conveyor__state" data-testid="conveyor-state">{{ t[state] }}</span>
      <span class="conveyor__speed">{{ formatNumber(speed, 2, locale) }} {{ unit }}</span>
      <span class="conveyor__count">{{ t.items }}: {{ items }}</span>
    </figcaption>
  </figure>
</template>

<style scoped>
.conveyor {
  margin: 0;
  display: inline-flex;
  flex-direction: column;
  gap: 4px;
  max-width: 100%;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  --conveyor-color: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.5);
}
.conveyor svg {
  max-width: 100%;
  height: auto;
}
.conveyor--running {
  --conveyor-color: rgb(var(--v-theme-success, 76, 175, 80));
}
.conveyor--jam {
  --conveyor-color: rgb(var(--v-theme-error, 176, 0, 32));
}
.conveyor__belt {
  fill: none;
  stroke: var(--conveyor-color);
  stroke-width: 2.5;
}
.conveyor__surface {
  stroke: var(--conveyor-color);
  stroke-width: 3;
  stroke-dasharray: 6 6;
}
.conveyor--running .conveyor__surface {
  animation: conveyor-surface var(--roller-duration) linear infinite;
}
.conveyor__roller circle {
  fill: rgb(var(--v-theme-surface, 255, 255, 255));
  stroke: var(--conveyor-color);
  stroke-width: 2;
}
.conveyor__roller line {
  stroke: var(--conveyor-color);
  stroke-width: 1.5;
}
.conveyor--running .conveyor__roller {
  animation: conveyor-roll var(--roller-duration) linear infinite;
}
.conveyor__leg {
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.35);
  stroke-width: 3;
}
.conveyor__item {
  transform: translateX(var(--item-x));
}
.conveyor__item rect {
  fill: rgba(var(--v-theme-primary, 25, 118, 210), 0.25);
  stroke: rgb(var(--v-theme-primary, 25, 118, 210));
  stroke-width: 1.5;
}
.conveyor--jam .conveyor__item rect {
  fill: rgba(var(--v-theme-error, 176, 0, 32), 0.2);
  stroke: rgb(var(--v-theme-error, 176, 0, 32));
}
.conveyor--running .conveyor__items {
  animation: conveyor-items var(--conveyor-duration) linear infinite;
}
.conveyor--reverse .conveyor__items,
.conveyor--reverse .conveyor__surface,
.conveyor--reverse .conveyor__roller {
  animation-direction: reverse;
}
.conveyor__caption {
  display: flex;
  flex-wrap: wrap;
  gap: 2px 12px;
  font-size: 0.8125rem;
}
.conveyor__state {
  font-weight: 600;
  color: var(--conveyor-color);
}
.conveyor--stopped .conveyor__state {
  color: inherit;
  opacity: 0.7;
}
.conveyor__speed,
.conveyor__count {
  font-variant-numeric: tabular-nums;
  opacity: 0.8;
}
@keyframes conveyor-roll {
  to {
    transform: rotate(360deg);
  }
}
@keyframes conveyor-surface {
  to {
    stroke-dashoffset: -12;
  }
}
@keyframes conveyor-items {
  from {
    transform: translateX(calc(var(--conveyor-length) * -0.15));
  }
  to {
    transform: translateX(calc(var(--conveyor-length) * 0.15));
  }
}
@media (prefers-reduced-motion: reduce) {
  .conveyor--running .conveyor__items,
  .conveyor--running .conveyor__roller,
  .conveyor--running .conveyor__surface {
    animation: none;
  }
}
</style>
