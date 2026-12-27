<script setup lang="ts">
import { computed } from 'vue'
import type { Zone } from '../types'
import { resolveColor, zoneColor } from '../utils/color'
import { describeArc, formatNumber, linearTicks, polarToCartesian, toFraction } from '../utils/math'

const props = withDefaults(
  defineProps<{
    value: number
    min?: number
    max?: number
    unit?: string
    label?: string
    decimals?: number
    zones?: Zone[]
    color?: string
    size?: number
    startAngle?: number
    endAngle?: number
    majorTicks?: number
    showTicks?: boolean
  }>(),
  {
    min: 0,
    max: 100,
    unit: '',
    label: '',
    decimals: 1,
    zones: () => [],
    color: 'primary',
    size: 200,
    startAngle: -135,
    endAngle: 135,
    majorTicks: 6,
    showTicks: true,
  },
)

const C = 100 // viewBox centre
const R = 80

const fraction = computed(() => toFraction(props.value, props.min, props.max))
const sweep = computed(() => props.endAngle - props.startAngle)
const valueAngle = computed(() => props.startAngle + fraction.value * sweep.value)

const trackPath = computed(() => describeArc(C, C, R, props.startAngle, props.endAngle))
const valuePath = computed(() => describeArc(C, C, R, props.startAngle, valueAngle.value))
const valueColor = computed(() => zoneColor(props.zones, props.value, props.color))

const zoneArcs = computed(() =>
  props.zones.map((z) => ({
    d: describeArc(
      C,
      C,
      R + 9,
      props.startAngle + toFraction(z.from, props.min, props.max) * sweep.value,
      props.startAngle + toFraction(z.to, props.min, props.max) * sweep.value,
    ),
    color: resolveColor(z.color),
  })),
)

const ticks = computed(() =>
  linearTicks(props.min, props.max, props.majorTicks).map((t) => {
    const angle = props.startAngle + toFraction(t, props.min, props.max) * sweep.value
    return { value: t, text: polarToCartesian(C, C, R - 18, angle) }
  }),
)

const displayValue = computed(() => formatNumber(props.value, props.decimals))
</script>

<template>
  <div
    class="radial-gauge"
    role="meter"
    :aria-valuemin="min"
    :aria-valuemax="max"
    :aria-valuenow="value"
    :aria-valuetext="`${displayValue} ${unit}`.trim()"
    :aria-label="label || undefined"
    :style="{ width: `${size}px` }"
  >
    <svg viewBox="0 0 200 172" width="100%">
      <path :d="trackPath" class="radial-gauge__track" />
      <path v-for="(z, i) in zoneArcs" :key="i" :d="z.d" :stroke="z.color" class="radial-gauge__zone" />
      <path v-if="valuePath" :d="valuePath" :stroke="valueColor" class="radial-gauge__value" />

      <g v-if="showTicks" class="radial-gauge__ticks">
        <text
          v-for="t in ticks"
          :key="t.value"
          :x="t.text.x"
          :y="t.text.y"
          text-anchor="middle"
          dominant-baseline="middle"
        >
          {{ t.value }}
        </text>
      </g>

      <text x="100" y="104" text-anchor="middle" class="radial-gauge__readout">
        {{ displayValue }}<tspan class="radial-gauge__unit" dx="3">{{ unit }}</tspan>
      </text>
      <text v-if="label" x="100" y="126" text-anchor="middle" class="radial-gauge__label">{{ label }}</text>
    </svg>
  </div>
</template>

<style scoped>
.radial-gauge {
  display: inline-block;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.radial-gauge__track {
  fill: none;
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.08);
  stroke-width: 10;
}
.radial-gauge__zone {
  fill: none;
  stroke-width: 3;
}
.radial-gauge__value {
  fill: none;
  stroke-width: 10;
}
.radial-gauge__ticks text {
  font-size: 9px;
  fill: currentColor;
  opacity: 0.55;
  font-variant-numeric: tabular-nums;
}
.radial-gauge__readout {
  font-size: 26px;
  font-weight: 600;
  fill: currentColor;
  font-variant-numeric: tabular-nums;
}
.radial-gauge__unit {
  font-size: 13px;
  font-weight: 400;
  opacity: 0.6;
}
.radial-gauge__label {
  font-size: 11px;
  fill: currentColor;
  opacity: 0.6;
}
</style>
