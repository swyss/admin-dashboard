<script setup lang="ts">
import { computed } from 'vue'
import type { HvacAction, HvacMode } from '../types'
import { formatNumber, snapToStep } from '../utils/math'

const props = withDefaults(
  defineProps<{
    /** Target temperature */
    modelValue: number
    mode?: HvacMode
    currentTemperature?: number | null
    humidity?: number | null
    action?: HvacAction
    min?: number
    max?: number
    step?: number
    unit?: string
    name?: string
    modes?: HvacMode[]
    disabled?: boolean
    locale?: string
    labels?: Partial<Record<HvacMode | HvacAction, string> & { target: string; current: string; humidity: string }>
  }>(),
  {
    mode: 'heat',
    currentTemperature: null,
    humidity: null,
    action: 'idle',
    min: 5,
    max: 30,
    step: 0.5,
    unit: '°C',
    name: '',
    modes: () => ['heat', 'auto', 'off'],
    disabled: false,
    locale: undefined,
    labels: () => ({}),
  },
)

const emit = defineEmits<{ 'update:modelValue': [value: number]; 'update:mode': [mode: HvacMode] }>()

const t = computed(() => ({
  heat: 'Heat',
  cool: 'Cool',
  auto: 'Auto',
  off: 'Off',
  heating: 'Heating',
  cooling: 'Cooling',
  idle: 'Idle',
  target: 'Target',
  current: 'Current',
  humidity: 'Humidity',
  ...props.labels,
}))

const off = computed(() => props.mode === 'off')
const decimals = computed(() => (props.step < 1 ? 1 : 0))
const fmt = (v: number) => formatNumber(v, decimals.value, props.locale)

function change(delta: number): void {
  const next = snapToStep(props.modelValue + delta, props.min, props.max, props.step)
  if (next !== props.modelValue) emit('update:modelValue', next)
}
</script>

<template>
  <div class="thermostat" :class="{ 'thermostat--off': off }" role="group" :aria-label="name || t.target">
    <div v-if="name" class="thermostat__name">{{ name }}</div>
    <div class="thermostat__main">
      <div>
        <div class="thermostat__caption">{{ t.current }}</div>
        <div class="thermostat__current">
          {{ currentTemperature === null ? '–' : fmt(currentTemperature) }}<span class="thermostat__unit">{{ unit }}</span>
        </div>
        <div class="thermostat__meta">
          <span class="thermostat__action" :class="`thermostat__action--${action}`">{{ t[action] }}</span>
          <span v-if="humidity !== null"> · {{ t.humidity }} {{ formatNumber(humidity, 0, locale) }} %</span>
        </div>
      </div>
      <div class="thermostat__target">
        <div class="thermostat__caption">{{ t.target }}</div>
        <div class="thermostat__stepper">
          <v-btn
            icon="mdi-minus"
            size="small"
            variant="outlined"
            :disabled="disabled || off || modelValue <= min"
            :aria-label="`${t.target} -${step}`"
            data-testid="thermostat-down"
            @click="change(-step)"
          />
          <span class="thermostat__value" data-testid="thermostat-target">{{ off ? '–' : fmt(modelValue) }}</span>
          <v-btn
            icon="mdi-plus"
            size="small"
            variant="outlined"
            :disabled="disabled || off || modelValue >= max"
            :aria-label="`${t.target} +${step}`"
            data-testid="thermostat-up"
            @click="change(step)"
          />
        </div>
      </div>
    </div>
    <v-btn-toggle
      :model-value="mode"
      mandatory
      density="compact"
      variant="outlined"
      divided
      class="thermostat__modes"
      :disabled="disabled"
      @update:model-value="emit('update:mode', $event)"
    >
      <v-btn v-for="m in modes" :key="m" :value="m" size="small">{{ t[m] }}</v-btn>
    </v-btn-toggle>
  </div>
</template>

<style scoped>
.thermostat {
  display: inline-flex;
  flex-direction: column;
  gap: 12px;
  min-width: 260px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.thermostat__name {
  font-weight: 600;
}
.thermostat__main {
  display: flex;
  justify-content: space-between;
  gap: 24px;
}
.thermostat__caption {
  font-size: 0.75rem;
  opacity: 0.6;
}
.thermostat__current {
  font-size: 2rem;
  font-weight: 600;
  line-height: 1.2;
  font-variant-numeric: tabular-nums;
}
.thermostat__unit {
  margin-left: 2px;
  font-size: 1rem;
  font-weight: 400;
  opacity: 0.6;
}
.thermostat__meta {
  font-size: 0.8125rem;
  opacity: 0.8;
}
.thermostat__action--heating {
  color: rgb(var(--v-theme-warning, 251, 140, 0));
}
.thermostat__action--cooling {
  color: rgb(var(--v-theme-info, 33, 150, 243));
}
.thermostat__target {
  text-align: right;
}
.thermostat__stepper {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 4px;
}
.thermostat__value {
  min-width: 48px;
  font-size: 1.25rem;
  font-weight: 600;
  text-align: center;
  font-variant-numeric: tabular-nums;
}
.thermostat--off .thermostat__current,
.thermostat--off .thermostat__value {
  opacity: 0.5;
}
.thermostat__modes {
  align-self: flex-start;
}
</style>
