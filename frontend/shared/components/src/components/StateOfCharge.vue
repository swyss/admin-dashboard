<script setup lang="ts">
import { computed } from 'vue'
import { resolveColor } from '../utils/color'
import { clamp, formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    value: number
    charging?: boolean
    power?: number | null
    orientation?: 'horizontal' | 'vertical'
    size?: number
    low?: number
    critical?: number
    showLabel?: boolean
    label?: string
  }>(),
  {
    charging: false,
    power: null,
    orientation: 'horizontal',
    size: 160,
    low: 20,
    critical: 10,
    showLabel: true,
    label: 'State of Charge',
  },
)

const soc = computed(() => clamp(props.value, 0, 100))
const level = computed(() => (soc.value <= props.critical ? 'error' : soc.value <= props.low ? 'warning' : 'success'))
const fill = computed(() => resolveColor(level.value))
const vertical = computed(() => props.orientation === 'vertical')

// Body 0..100 x 0..50 (horizontal). Vertical uses a rotated group.
const fillWidth = computed(() => (soc.value / 100) * 88)
</script>

<template>
  <div
    class="soc"
    :class="{ 'soc--vertical': vertical }"
    role="meter"
    aria-valuemin="0"
    aria-valuemax="100"
    :aria-valuenow="soc"
    :aria-label="label"
    :aria-valuetext="`${formatNumber(soc, 0)} %${charging ? ', charging' : ''}`"
  >
    <svg
      :viewBox="vertical ? '0 0 60 112' : '0 0 112 60'"
      :width="vertical ? size * 0.54 : size"
      :height="vertical ? size : size * 0.54"
    >
      <g :transform="vertical ? 'translate(4 108) rotate(-90)' : 'translate(2 4)'">
        <rect x="0" y="0" width="100" height="52" rx="4" class="soc__body" />
        <rect x="101" y="17" width="5" height="18" rx="1" class="soc__cap" />
        <rect x="6" y="6" width="88" height="40" rx="2" class="soc__track" />
        <rect x="6" y="6" :width="fillWidth" height="40" rx="2" :fill="fill" class="soc__fill" />
      </g>
    </svg>
    <div v-if="showLabel" class="soc__text">
      <span class="soc__value">{{ formatNumber(soc, 0) }}&nbsp;%</span>
      <span v-if="power !== null || charging" class="soc__power">
        <span v-if="charging" class="soc__charging" aria-hidden="true">▲</span>
        <template v-if="power !== null">{{ power >= 0 ? '+' : '' }}{{ formatNumber(power, 1) }}&nbsp;kW</template>
      </span>
    </div>
  </div>
</template>

<style scoped>
.soc {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.soc--vertical {
  flex-direction: column;
}
.soc__body {
  fill: none;
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.45);
  stroke-width: 2;
}
.soc__cap {
  fill: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.45);
}
.soc__track {
  fill: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.06);
}
.soc__fill {
  transition: width 0.6s ease;
}
.soc__text {
  display: flex;
  flex-direction: column;
  align-items: center;
  font-variant-numeric: tabular-nums;
}
.soc__value {
  font-size: 1.5rem;
  font-weight: 600;
}
.soc__power {
  font-size: 0.8125rem;
  opacity: 0.7;
}
.soc__charging {
  margin-right: 2px;
  font-size: 0.7em;
  color: rgb(var(--v-theme-success, 76, 175, 80));
}
@media (prefers-reduced-motion: reduce) {
  .soc__fill {
    transition: none;
  }
}
</style>
