<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { resolveColor } from '../utils/color'
import { formatNumber, linearTicks, toFraction } from '../utils/math'

const props = withDefaults(
  defineProps<{
    value: number
    min?: number
    max?: number
    unit?: string
    label?: string
    decimals?: number
    minMarker?: number | null
    maxMarker?: number | null
    trackExtremes?: boolean
    height?: number
    color?: string
  }>(),
  {
    min: -20,
    max: 60,
    unit: '°C',
    label: '',
    decimals: 1,
    minMarker: null,
    maxMarker: null,
    trackExtremes: false,
    height: 220,
    color: 'primary',
  },
)

const emit = defineEmits<{ extremes: [{ min: number; max: number }] }>()

// Recorded extremes (when trackExtremes is enabled)
const seenMin = ref(props.value)
const seenMax = ref(props.value)
watch(
  () => props.value,
  (v) => {
    if (!props.trackExtremes) return
    if (v < seenMin.value) seenMin.value = v
    if (v > seenMax.value) seenMax.value = v
    emit('extremes', { min: seenMin.value, max: seenMax.value })
  },
)
function resetExtremes(): void {
  seenMin.value = props.value
  seenMax.value = props.value
}
defineExpose({ resetExtremes })

const effectiveMin = computed(() => props.minMarker ?? (props.trackExtremes ? seenMin.value : null))
const effectiveMax = computed(() => props.maxMarker ?? (props.trackExtremes ? seenMax.value : null))

// Tube: y 10 (max) .. 150 (min)
const TOP = 10
const SPAN = 140
const y = (v: number) => TOP + SPAN * (1 - toFraction(v, props.min, props.max))
const liquidColor = computed(() => resolveColor(props.color))
const ticks = computed(() => linearTicks(props.min, props.max, 5))
const display = computed(() => `${formatNumber(props.value, props.decimals)} ${props.unit}`)
</script>

<template>
  <div
    class="thermo"
    role="meter"
    :aria-valuemin="min"
    :aria-valuemax="max"
    :aria-valuenow="value"
    :aria-valuetext="display"
    :aria-label="label || 'Temperature'"
  >
    <svg viewBox="0 0 90 160" :height="height" :width="(height * 90) / 160">
      <rect x="32" y="10" width="16" height="140" class="thermo__tube" />
      <rect x="32" :y="y(value)" width="16" :height="150 - y(value)" :fill="liquidColor" class="thermo__liquid" />

      <g class="thermo__ticks">
        <template v-for="t in ticks" :key="t">
          <line x1="52" x2="58" :y1="y(t)" :y2="y(t)" />
          <text x="61" :y="y(t) + 3">{{ t }}</text>
        </template>
      </g>
      <g v-if="effectiveMax !== null" class="thermo__marker thermo__marker--max">
        <path :d="`M 28 ${y(effectiveMax)} l -8 -4 v 8 z`" />
        <title>max {{ formatNumber(effectiveMax, decimals) }} {{ unit }}</title>
      </g>
      <g v-if="effectiveMin !== null" class="thermo__marker thermo__marker--min">
        <path :d="`M 28 ${y(effectiveMin)} l -8 -4 v 8 z`" />
        <title>min {{ formatNumber(effectiveMin, decimals) }} {{ unit }}</title>
      </g>
    </svg>
    <div class="thermo__readout">{{ display }}</div>
    <div v-if="label" class="thermo__label">{{ label }}</div>
  </div>
</template>

<style scoped>
.thermo {
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.thermo__tube {
  fill: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.06);
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.3);
  stroke-width: 1;
}
.thermo__liquid {
  transition:
    y 0.6s ease,
    height 0.6s ease;
}
.thermo__ticks line {
  stroke: currentColor;
  opacity: 0.5;
}
.thermo__ticks text {
  font-size: 9px;
  fill: currentColor;
  opacity: 0.6;
}
.thermo__marker--max path {
  fill: rgb(var(--v-theme-error, 176, 0, 32));
}
.thermo__marker--min path {
  fill: rgb(var(--v-theme-info, 33, 150, 243));
}
.thermo__readout {
  margin-top: 4px;
  font-size: 1.125rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.thermo__label {
  font-size: 0.8125rem;
  opacity: 0.6;
}
</style>
