<script setup lang="ts">
import { computed } from 'vue'
import { clamp, formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    /** Momentary flow */
    value: number
    unit?: string
    max?: number
    /** Totalizer (counted quantity) */
    total?: number | null
    totalUnit?: string
    decimals?: number
    /** Values below the low-flow cut-off are shown as zero */
    lowCut?: number
    alarmHigh?: number | null
    /** ISA tag, e.g. FIT-101 */
    tag?: string
    label?: string
    locale?: string
    labels?: Partial<Record<'total' | 'high', string>>
  }>(),
  {
    unit: 'm³/h',
    max: 100,
    total: null,
    totalUnit: 'm³',
    decimals: 1,
    lowCut: 0,
    alarmHigh: null,
    tag: 'FI',
    label: '',
    locale: undefined,
    labels: () => ({}),
  },
)

const t = computed(() => ({ total: 'Total', high: 'High', ...props.labels }))
const shown = computed(() => (Math.abs(props.value) < props.lowCut ? 0 : props.value))
const ratio = computed(() => clamp(props.max > 0 ? shown.value / props.max : 0, 0, 1))
const high = computed(() => props.alarmHigh !== null && shown.value >= props.alarmHigh)
const tagParts = computed(() => {
  const [letters = '', number = ''] = props.tag.split('-')
  return { letters, number }
})
</script>

<template>
  <div class="flowmeter" :class="{ 'flowmeter--high': high }" role="group" :aria-label="`${label || tag}: ${formatNumber(shown, decimals, locale)} ${unit}`">
    <!-- ISA-5.1 instrument bubble -->
    <svg viewBox="0 0 56 56" width="56" height="56" class="flowmeter__bubble" aria-hidden="true">
      <circle cx="28" cy="28" r="25" />
      <line x1="3" y1="28" x2="53" y2="28" />
      <text x="28" y="23">{{ tagParts.letters }}</text>
      <text x="28" y="43">{{ tagParts.number }}</text>
    </svg>
    <div class="flowmeter__body">
      <div v-if="label" class="flowmeter__label">{{ label }}</div>
      <div class="flowmeter__value">
        <span data-testid="flow-value">{{ formatNumber(shown, decimals, locale) }}</span>
        <small>{{ unit }}</small>
        <span v-if="high" class="flowmeter__alarm">{{ t.high }}</span>
      </div>
      <div class="flowmeter__bar" role="presentation">
        <span :style="{ width: `${ratio * 100}%` }" />
        <i v-if="alarmHigh !== null" :style="{ left: `${clamp(alarmHigh / max, 0, 1) * 100}%` }" />
      </div>
      <div v-if="total !== null" class="flowmeter__total">
        {{ t.total }} <span data-testid="flow-total">{{ formatNumber(total, 0, locale) }}</span> {{ totalUnit }}
      </div>
    </div>
  </div>
</template>

<style scoped>
.flowmeter {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  min-width: 220px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  --fm-color: rgb(var(--v-theme-info, 33, 150, 243));
}
.flowmeter--high {
  --fm-color: rgb(var(--v-theme-error, 176, 0, 32));
}
.flowmeter__bubble {
  flex-shrink: 0;
}
.flowmeter__bubble circle {
  fill: none;
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.6);
  stroke-width: 2;
}
.flowmeter__bubble line {
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.6);
  stroke-width: 1.5;
}
.flowmeter__bubble text {
  font-size: 12px;
  font-weight: 600;
  text-anchor: middle;
  fill: currentColor;
}
.flowmeter__body {
  flex: 1;
  min-width: 0;
}
.flowmeter__label {
  font-size: 0.75rem;
  opacity: 0.7;
}
.flowmeter__value {
  display: flex;
  align-items: baseline;
  gap: 4px;
  font-size: 1.5rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  line-height: 1.2;
}
.flowmeter__value small {
  font-size: 0.8125rem;
  font-weight: 400;
  opacity: 0.7;
}
.flowmeter__alarm {
  font-size: 0.6875rem;
  font-weight: 500;
  padding: 0 4px;
  border-radius: 3px;
  border: 1px solid var(--fm-color);
  color: var(--fm-color);
}
.flowmeter__bar {
  position: relative;
  height: 6px;
  margin: 4px 0;
  border-radius: 3px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.12);
}
.flowmeter__bar span {
  display: block;
  height: 100%;
  border-radius: 3px;
  background: var(--fm-color);
  transition: width 0.4s;
}
.flowmeter__bar i {
  position: absolute;
  top: -3px;
  width: 2px;
  height: 12px;
  background: rgb(var(--v-theme-error, 176, 0, 32));
}
.flowmeter__total {
  font-size: 0.75rem;
  opacity: 0.8;
  font-variant-numeric: tabular-nums;
}
</style>
