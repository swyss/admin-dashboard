<script setup lang="ts">
import { computed } from 'vue'
import { resolveColor } from '../utils/color'
import { clamp, formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    value: number
    capacity?: number | null
    unit?: string
    label?: string
    color?: string
    highAlarm?: number | null
    lowAlarm?: number | null
    width?: number
    height?: number
    animated?: boolean
  }>(),
  {
    capacity: null,
    unit: 'L',
    label: '',
    color: 'info',
    highAlarm: null,
    lowAlarm: null,
    width: 140,
    height: 200,
    animated: true,
  },
)

const level = computed(() => clamp(props.value, 0, 100))

// Tank inner area: x 10..90, y 10..150 (height 140)
const TOP = 10
const INNER = 140
const surfaceY = computed(() => TOP + INNER * (1 - level.value / 100))
const fillHeight = computed(() => INNER * (level.value / 100))
const lineY = (pct: number) => TOP + INNER * (1 - clamp(pct, 0, 100) / 100)

const alarm = computed(() => {
  if (props.highAlarm !== null && level.value >= props.highAlarm) return 'high'
  if (props.lowAlarm !== null && level.value <= props.lowAlarm) return 'low'
  return null
})
const fill = computed(() => resolveColor(alarm.value ? 'error' : props.color))
const volume = computed(() => (props.capacity === null ? null : (props.capacity * level.value) / 100))
</script>

<template>
  <div
    class="tank"
    role="meter"
    aria-valuemin="0"
    aria-valuemax="100"
    :aria-valuenow="level"
    :aria-label="label || 'Tank level'"
    :aria-valuetext="`${formatNumber(level, 1)} %${alarm ? `, ${alarm} alarm` : ''}`"
  >
    <svg viewBox="0 0 120 160" :width="width" :height="height">
      <rect x="10" y="10" width="80" height="140" class="tank__track" />
      <rect
        x="10"
        :y="surfaceY"
        width="80"
        :height="fillHeight"
        :fill="fill"
        :class="{ 'tank__fill--animated': animated }"
      />
      <rect x="10" y="10" width="80" height="140" class="tank__shell" />
      <g class="tank__scale">
        <template v-for="p in [0, 25, 50, 75, 100]" :key="p">
          <line x1="90" :x2="95" :y1="lineY(p)" :y2="lineY(p)" />
          <text x="98" :y="lineY(p) + 3">{{ p }}</text>
        </template>
      </g>
      <line v-if="highAlarm !== null" class="tank__alarm" x1="10" x2="90" :y1="lineY(highAlarm)" :y2="lineY(highAlarm)" />
      <line v-if="lowAlarm !== null" class="tank__alarm" x1="10" x2="90" :y1="lineY(lowAlarm)" :y2="lineY(lowAlarm)" />
    </svg>
    <div class="tank__caption">
      <span class="tank__readout" :class="{ 'tank__readout--alarm': alarm }">{{ formatNumber(level, 0) }} %</span>
      <span v-if="label" class="tank__label">{{ label }}</span>
      <span v-if="volume !== null" class="tank__volume">{{ formatNumber(volume, 0) }} / {{ capacity }} {{ unit }}</span>
    </div>
  </div>
</template>

<style scoped>
.tank {
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.tank__track {
  fill: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.06);
}
.tank__shell {
  fill: none;
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.4);
  stroke-width: 1.5;
}
.tank__fill--animated {
  transition:
    y 0.6s ease,
    height 0.6s ease;
}
.tank__scale line {
  stroke: currentColor;
  opacity: 0.4;
}
.tank__scale text {
  font-size: 7px;
  fill: currentColor;
  opacity: 0.6;
}
.tank__alarm {
  stroke: rgb(var(--v-theme-error, 176, 0, 32));
  stroke-dasharray: 3 2;
  stroke-width: 1;
}
.tank__caption {
  display: flex;
  flex-direction: column;
  align-items: center;
  font-size: 0.8125rem;
  line-height: 1.35;
}
.tank__readout {
  font-size: 1.125rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.tank__readout--alarm {
  color: rgb(var(--v-theme-error, 176, 0, 32));
}
.tank__label {
  opacity: 0.7;
}
.tank__volume {
  opacity: 0.7;
  font-variant-numeric: tabular-nums;
}
@media (prefers-reduced-motion: reduce) {
  .tank__fill--animated {
    transition: none;
  }
}
</style>
