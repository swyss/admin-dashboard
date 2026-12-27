<script setup lang="ts">
import { computed } from 'vue'
import type { SmartThermostatMode } from '../types'
import { clamp, formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    temperature?: number | null
    /** Heating setpoint; in heatcool mode the lower bound */
    setpoint?: number | null
    coolSetpoint?: number | null
    mode?: SmartThermostatMode | null
    modes?: SmartThermostatMode[] | null
    hvac?: 'idle' | 'heating' | 'cooling' | 'off' | null
    humidity?: number | null
    min?: number
    max?: number
    step?: number
    unit?: string
    editable?: boolean
    size?: number
    locale?: string
    labels?: Partial<Record<SmartThermostatMode | 'idle' | 'heating' | 'cooling' | 'target' | 'humidity' | 'coolTo', string>>
  }>(),
  {
    temperature: null,
    setpoint: null,
    coolSetpoint: null,
    mode: 'heat',
    modes: null,
    hvac: null,
    humidity: null,
    min: 5,
    max: 35,
    step: 0.5,
    unit: '°C',
    editable: false,
    size: 220,
    locale: undefined,
    labels: () => ({}),
  },
)
const emit = defineEmits<{
  'update:setpoint': [value: number]
  'update:coolSetpoint': [value: number]
  'update:mode': [value: SmartThermostatMode]
}>()

const t = computed(() => ({
  off: 'Off',
  heat: 'Heat',
  cool: 'Cool',
  heatcool: 'Heat · Cool',
  auto: 'Auto',
  eco: 'Eco',
  idle: 'Idle',
  heating: 'Heating',
  cooling: 'Cooling',
  target: 'Target',
  humidity: 'Humidity',
  coolTo: 'Cool to',
  ...props.labels,
}))

// 270° arc from 135° (bottom left) to 405° (bottom right)
const START = 135
const SWEEP = 270
const R = 80
const fraction = (v: number) => clamp((v - props.min) / (props.max - props.min), 0, 1)
function point(f: number): { x: number; y: number } {
  const a = ((START + f * SWEEP) * Math.PI) / 180
  return { x: 100 + R * Math.cos(a), y: 100 + R * Math.sin(a) }
}
function arc(from: number, to: number): string {
  const a = point(from)
  const b = point(to)
  const large = (to - from) * SWEEP > 180 ? 1 : 0
  return `M ${a.x.toFixed(2)} ${a.y.toFixed(2)} A ${R} ${R} 0 ${large} 1 ${b.x.toFixed(2)} ${b.y.toFixed(2)}`
}
const active = computed(() => props.mode !== 'off' && props.mode !== null)
const showCool = computed(() => props.mode === 'cool')
const target = computed(() => (showCool.value ? props.coolSetpoint : props.setpoint))
const rangeArc = computed(() => {
  if (props.mode === 'heatcool' && props.setpoint != null && props.coolSetpoint != null) {
    return arc(fraction(props.setpoint), fraction(props.coolSetpoint))
  }
  if (target.value == null || props.temperature == null) return null
  const a = fraction(Math.min(props.temperature, target.value))
  const b = fraction(Math.max(props.temperature, target.value))
  return b - a > 0.005 ? arc(a, b) : null
})
const tempMarker = computed(() => (props.temperature == null ? null : point(fraction(props.temperature))))
const targetMarker = computed(() => (target.value == null ? null : point(fraction(target.value))))
const coolMarker = computed(() =>
  props.mode === 'heatcool' && props.coolSetpoint != null ? point(fraction(props.coolSetpoint)) : null,
)
const fmt = (v: number | null | undefined, d = 1) => (v == null ? '–' : formatNumber(v, d, props.locale))
const round = (v: number) => Math.round(v / props.step) * props.step

function change(direction: 1 | -1, which: 'heat' | 'cool' = showCool.value ? 'cool' : 'heat'): void {
  const base = which === 'cool' ? props.coolSetpoint : props.setpoint
  if (base == null) return
  const next = clamp(round(base + direction * props.step), props.min, props.max)
  if (which === 'cool') emit('update:coolSetpoint', next)
  else emit('update:setpoint', next)
}
</script>

<template>
  <div class="thermo" :class="[`thermo--${hvac ?? 'idle'}`, { 'thermo--off': !active }]" data-testid="thermostat">
    <svg viewBox="0 0 200 200" :width="size" :height="size" role="img" :aria-label="`${fmt(temperature)} ${unit}, ${t.target} ${fmt(target)} ${unit}`">
      <path :d="arc(0, 1)" class="thermo__track" />
      <path v-if="rangeArc && active" :d="rangeArc" class="thermo__range" />
      <circle v-if="tempMarker" :cx="tempMarker.x" :cy="tempMarker.y" r="4" class="thermo__current" />
      <circle v-if="targetMarker && active" :cx="targetMarker.x" :cy="targetMarker.y" r="8" class="thermo__target" />
      <circle v-if="coolMarker && active" :cx="coolMarker.x" :cy="coolMarker.y" r="8" class="thermo__target thermo__target--cool" />
      <text x="100" y="78" class="thermo__state">{{ active ? t[hvac ?? 'idle'] : t.off }}</text>
      <text x="100" y="114" class="thermo__value" data-testid="thermostat-target">{{ active ? fmt(target) : '–' }}</text>
      <text x="100" y="138" class="thermo__ambient">{{ fmt(temperature) }} {{ unit }}</text>
      <text v-if="humidity != null" x="100" y="156" class="thermo__ambient">{{ fmt(humidity, 0) }} %</text>
    </svg>

    <div v-if="editable && active && mode !== 'eco'" class="thermo__buttons">
      <button type="button" class="thermo__btn" :aria-label="`${t.target} −`" data-testid="thermostat-down" @click="change(-1)">
        <span class="mdi mdi-minus" />
      </button>
      <button type="button" class="thermo__btn" :aria-label="`${t.target} +`" data-testid="thermostat-up" @click="change(1)">
        <span class="mdi mdi-plus" />
      </button>
    </div>
    <div v-if="editable && mode === 'heatcool' && coolSetpoint != null" class="thermo__buttons thermo__buttons--cool">
      <span>{{ t.coolTo }} {{ fmt(coolSetpoint) }}</span>
      <button type="button" class="thermo__btn" :aria-label="`${t.coolTo} −`" @click="change(-1, 'cool')"><span class="mdi mdi-minus" /></button>
      <button type="button" class="thermo__btn" :aria-label="`${t.coolTo} +`" @click="change(1, 'cool')"><span class="mdi mdi-plus" /></button>
    </div>

    <div v-if="modes && modes.length" class="thermo__modes" role="group">
      <button
        v-for="m in modes"
        :key="m"
        type="button"
        class="thermo__mode"
        :class="{ 'thermo__mode--on': m === mode }"
        :aria-pressed="m === mode"
        :disabled="!editable"
        :data-testid="`thermostat-mode-${m}`"
        @click="emit('update:mode', m)"
      >
        {{ t[m] }}
      </button>
    </div>
  </div>
</template>

<style scoped>
.thermo {
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  --thermo: rgb(var(--v-theme-warning, 251, 140, 0));
}
.thermo--cooling {
  --thermo: rgb(var(--v-theme-info, 33, 150, 243));
}
.thermo--idle {
  --thermo: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.55);
}
.thermo__track {
  fill: none;
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.1);
  stroke-width: 14;
  stroke-linecap: round;
}
.thermo__range {
  fill: none;
  stroke: var(--thermo);
  stroke-width: 14;
  stroke-linecap: round;
  opacity: 0.8;
}
.thermo__current {
  fill: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.thermo__target {
  fill: rgb(var(--v-theme-surface, 255, 255, 255));
  stroke: rgb(var(--v-theme-warning, 251, 140, 0));
  stroke-width: 3;
}
.thermo__target--cool {
  stroke: rgb(var(--v-theme-info, 33, 150, 243));
}
.thermo__state {
  font-size: 11px;
  text-anchor: middle;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  fill: var(--thermo);
  font-weight: 600;
}
.thermo__value {
  font-size: 40px;
  font-weight: 300;
  text-anchor: middle;
  fill: currentColor;
  font-variant-numeric: tabular-nums;
}
.thermo__ambient {
  font-size: 12px;
  text-anchor: middle;
  fill: currentColor;
  opacity: 0.7;
}
.thermo--off .thermo__state {
  fill: currentColor;
  opacity: 0.6;
}
.thermo__buttons {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 0.8125rem;
}
.thermo__btn {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.25);
  background: transparent;
  color: inherit;
  font-size: 20px;
  cursor: pointer;
}
.thermo__btn:focus-visible,
.thermo__mode:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
  outline-offset: 2px;
}
.thermo__modes {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 4px;
}
.thermo__mode {
  padding: 2px 10px;
  border-radius: 999px;
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.25);
  background: transparent;
  color: inherit;
  font: inherit;
  font-size: 0.75rem;
  cursor: pointer;
}
.thermo__mode:disabled {
  cursor: default;
}
.thermo__mode--on {
  background: rgb(var(--v-theme-primary, 25, 118, 210));
  border-color: rgb(var(--v-theme-primary, 25, 118, 210));
  color: rgb(var(--v-theme-on-primary, 255, 255, 255));
}
</style>
