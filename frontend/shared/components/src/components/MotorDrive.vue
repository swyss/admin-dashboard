<script setup lang="ts">
import { computed, useId } from 'vue'
import type { EquipmentState } from '../types'
import { clamp, formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    state?: EquipmentState
    /** Actual speed in rpm */
    speed?: number
    maxSpeed?: number
    /** Motor current in A (optional) */
    current?: number | null
    ratedCurrent?: number | null
    /** Output frequency of the drive in Hz (optional) */
    frequency?: number | null
    direction?: 'cw' | 'ccw'
    size?: number
    label?: string
    locale?: string
    labels?: Partial<Record<EquipmentState | 'speed' | 'current' | 'frequency', string>>
  }>(),
  {
    state: 'stopped',
    speed: 0,
    maxSpeed: 1500,
    current: null,
    ratedCurrent: null,
    frequency: null,
    direction: 'cw',
    size: 150,
    label: '',
    locale: undefined,
    labels: () => ({}),
  },
)

const markerId = `motor-arrow-${useId()}`
const t = computed(() => ({
  stopped: 'Stopped',
  starting: 'Starting',
  running: 'Running',
  fault: 'Fault',
  maintenance: 'Maintenance',
  speed: 'Speed',
  current: 'Current',
  frequency: 'Frequency',
  ...props.labels,
}))
const ratio = computed(() => clamp(props.maxSpeed > 0 ? props.speed / props.maxSpeed : 0, 0, 1))
const spinning = computed(() => (props.state === 'running' || props.state === 'starting') && ratio.value > 0.01)
const duration = computed(() => `${(0.4 + (1 - ratio.value) * 2.4).toFixed(2)}s`)
const overload = computed(() => props.current !== null && props.ratedCurrent !== null && props.current > props.ratedCurrent)
</script>

<template>
  <figure
    class="motor"
    :class="[`motor--${state}`, { 'motor--overload': overload }]"
    role="img"
    :aria-label="`${label || 'Motor'}: ${t[state]}, ${formatNumber(speed, 0, locale)} rpm`"
    :style="{ '--motor-duration': duration }"
  >
    <svg viewBox="0 0 120 120" :width="size" :height="size">
      <circle cx="60" cy="60" r="44" class="motor__housing" />
      <g class="motor__rotor" :class="{ 'motor__rotor--spin': spinning, 'motor__rotor--ccw': direction === 'ccw' }">
        <path v-for="a in [0, 120, 240]" :key="a" d="M 60 60 L 60 24 A 10 10 0 0 1 72 34 Z" class="motor__blade" :transform="`rotate(${a} 60 60)`" />
      </g>
      <circle cx="60" cy="60" r="12" class="motor__hub" />
      <text x="60" y="65" class="motor__m">M</text>
      <path
        :d="direction === 'cw' ? 'M 96 30 A 50 50 0 0 1 108 56' : 'M 24 30 A 50 50 0 0 0 12 56'"
        class="motor__dir"
        :marker-end="`url(#${markerId})`"
      />
      <defs>
        <marker :id="markerId" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
          <path d="M 0 0 L 10 5 L 0 10 z" class="motor__arrowhead" />
        </marker>
      </defs>
    </svg>
    <figcaption class="motor__caption">
      <div class="motor__head">
        <span v-if="label" class="motor__label">{{ label }}</span>
        <span class="motor__state" data-testid="motor-state">{{ t[state] }}</span>
      </div>
      <div class="motor__bar" role="presentation"><span :style="{ width: `${ratio * 100}%` }" /></div>
      <dl class="motor__values">
        <dt>{{ t.speed }}</dt>
        <dd>{{ formatNumber(speed, 0, locale) }} rpm</dd>
        <template v-if="frequency !== null">
          <dt>{{ t.frequency }}</dt>
          <dd>{{ formatNumber(frequency, 1, locale) }} Hz</dd>
        </template>
        <template v-if="current !== null">
          <dt>{{ t.current }}</dt>
          <dd class="motor__current">{{ formatNumber(current, 1, locale) }} A</dd>
        </template>
      </dl>
    </figcaption>
  </figure>
</template>

<style scoped>
.motor {
  margin: 0;
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  --motor-color: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.5);
}
.motor--running {
  --motor-color: rgb(var(--v-theme-success, 76, 175, 80));
}
.motor--starting {
  --motor-color: rgb(var(--v-theme-info, 33, 150, 243));
}
.motor--fault {
  --motor-color: rgb(var(--v-theme-error, 176, 0, 32));
}
.motor--maintenance {
  --motor-color: rgb(var(--v-theme-warning, 251, 140, 0));
}
.motor__housing {
  fill: none;
  stroke: var(--motor-color);
  stroke-width: 3;
}
.motor__blade {
  fill: var(--motor-color);
  opacity: 0.35;
}
.motor__rotor {
  transform-origin: 60px 60px;
}
.motor__rotor--spin {
  animation: motor-spin var(--motor-duration) linear infinite;
}
.motor__rotor--ccw {
  animation-direction: reverse;
}
.motor__hub {
  fill: rgb(var(--v-theme-surface, 255, 255, 255));
  stroke: var(--motor-color);
  stroke-width: 2;
}
.motor__m {
  font-size: 15px;
  font-weight: 700;
  text-anchor: middle;
  fill: var(--motor-color);
}
.motor__dir {
  fill: none;
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.4);
  stroke-width: 2;
}
.motor__arrowhead {
  fill: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.4);
}
.motor__caption {
  width: 100%;
  min-width: 140px;
  font-size: 0.8125rem;
}
.motor__head {
  display: flex;
  justify-content: space-between;
  gap: 8px;
}
.motor__state {
  color: var(--motor-color);
  font-weight: 600;
}
.motor--stopped .motor__state {
  color: inherit;
  opacity: 0.7;
}
.motor__bar {
  height: 4px;
  margin: 4px 0;
  border-radius: 2px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.12);
}
.motor__bar span {
  display: block;
  height: 100%;
  border-radius: 2px;
  background: var(--motor-color);
  transition: width 0.4s;
}
.motor__values {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: 0 8px;
  margin: 0;
}
.motor__values dt {
  opacity: 0.65;
}
.motor__values dd {
  margin: 0;
  text-align: right;
  font-variant-numeric: tabular-nums;
}
.motor--overload .motor__current {
  color: rgb(var(--v-theme-error, 176, 0, 32));
  font-weight: 600;
}
@keyframes motor-spin {
  to {
    transform: rotate(360deg);
  }
}
@media (prefers-reduced-motion: reduce) {
  .motor__rotor--spin {
    animation: none;
  }
}
</style>
