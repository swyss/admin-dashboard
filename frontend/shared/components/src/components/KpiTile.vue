<script setup lang="ts">
import { computed } from 'vue'
import { formatNumber } from '../utils/math'
import Sparkline from './Sparkline.vue'

const props = withDefaults(
  defineProps<{
    label: string
    value: number | null
    unit?: string
    decimals?: number
    /** Comparison value (e.g. previous period) for the delta */
    previous?: number | null
    deltaMode?: 'percent' | 'absolute'
    /** Colors the delta: an increase is good (true) or bad (false) */
    higherIsBetter?: boolean
    comparisonLabel?: string
    /** Optional history for a sparkline */
    trend?: readonly number[]
    status?: 'ok' | 'warning' | 'error' | null
    /** Preformatted text instead of the numeric value (e.g. durations) */
    display?: string | null
    locale?: string
  }>(),
  {
    unit: '',
    decimals: 1,
    previous: null,
    deltaMode: 'percent',
    higherIsBetter: true,
    comparisonLabel: 'vs. previous period',
    trend: () => [],
    status: null,
    display: null,
    locale: undefined,
  },
)

const delta = computed(() => {
  if (props.value === null || props.previous === null) return null
  const diff = props.value - props.previous
  if (props.deltaMode === 'absolute') return { diff, text: `${diff >= 0 ? '+' : ''}${formatNumber(diff, props.decimals, props.locale)} ${props.unit}`.trim() }
  if (props.previous === 0) return null
  const pct = (diff / Math.abs(props.previous)) * 100
  return { diff, text: `${pct >= 0 ? '+' : ''}${formatNumber(pct, 1, props.locale)} %` }
})
const deltaTone = computed(() => {
  if (!delta.value || delta.value.diff === 0) return 'neutral'
  return delta.value.diff > 0 === props.higherIsBetter ? 'good' : 'bad'
})
const shown = computed(() =>
  props.display !== null ? props.display : props.value === null ? '–' : formatNumber(props.value, props.decimals, props.locale),
)
</script>

<template>
  <div class="kpi" role="group" :aria-label="`${label}: ${shown} ${unit}`.trim()">
    <div class="kpi__head">
      <span class="kpi__label">{{ label }}</span>
      <span v-if="status" class="kpi__status" :class="`kpi__status--${status}`" :aria-label="status" />
    </div>
    <div class="kpi__value">
      {{ shown }}<span v-if="unit" class="kpi__unit">{{ unit }}</span>
    </div>
    <div v-if="delta" class="kpi__delta" :class="`kpi__delta--${deltaTone}`" data-testid="kpi-delta">
      <span aria-hidden="true">{{ delta.diff > 0 ? '▲' : delta.diff < 0 ? '▼' : '■' }}</span>
      {{ delta.text }}
      <span class="kpi__compare">{{ comparisonLabel }}</span>
    </div>
    <Sparkline v-if="trend.length > 1" :values="trend" :width="160" :height="28" area class="kpi__spark" :label="label" />
  </div>
</template>

<style scoped>
.kpi {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 150px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.kpi__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.kpi__label {
  font-size: 0.8125rem;
  opacity: 0.65;
}
.kpi__status {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}
.kpi__status--ok {
  background: rgb(var(--v-theme-success, 76, 175, 80));
}
.kpi__status--warning {
  background: rgb(var(--v-theme-warning, 251, 140, 0));
}
.kpi__status--error {
  background: rgb(var(--v-theme-error, 176, 0, 32));
}
.kpi__value {
  font-size: 1.75rem;
  font-weight: 600;
  line-height: 1.2;
  font-variant-numeric: tabular-nums;
}
.kpi__unit {
  margin-left: 4px;
  font-size: 0.875rem;
  font-weight: 400;
  opacity: 0.6;
}
.kpi__delta {
  font-size: 0.75rem;
  font-variant-numeric: tabular-nums;
}
.kpi__delta--good {
  color: rgb(var(--v-theme-success, 76, 175, 80));
}
.kpi__delta--bad {
  color: rgb(var(--v-theme-error, 176, 0, 32));
}
.kpi__compare {
  margin-left: 4px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  opacity: 0.55;
}
.kpi__spark {
  margin-top: 6px;
}
</style>
