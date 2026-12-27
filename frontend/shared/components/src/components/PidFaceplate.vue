<script setup lang="ts">
import { computed } from 'vue'
import type { ControlMode } from '../types'
import { clamp, formatNumber, toFraction } from '../utils/math'

const props = withDefaults(
  defineProps<{
    /** Process value, setpoint and controller output (0..100 %) */
    pv: number
    sp: number
    out: number
    mode?: ControlMode
    unit?: string
    min?: number
    max?: number
    decimals?: number
    /** Increment for the setpoint and (manual) output buttons */
    step?: number
    alarmHigh?: number | null
    alarmLow?: number | null
    /** Enables the operator buttons */
    editable?: boolean
    /** Cascade is only offered when the loop has an external setpoint */
    allowCascade?: boolean
    tag?: string
    label?: string
    locale?: string
    labels?: Partial<Record<ControlMode | 'pv' | 'sp' | 'out' | 'deviation' | 'high' | 'low', string>>
  }>(),
  {
    mode: 'auto',
    unit: '°C',
    min: 0,
    max: 100,
    decimals: 1,
    step: 0.5,
    alarmHigh: null,
    alarmLow: null,
    editable: false,
    allowCascade: false,
    tag: 'TIC',
    label: '',
    locale: undefined,
    labels: () => ({}),
  },
)
const emit = defineEmits<{ 'update:sp': [value: number]; 'update:out': [value: number]; 'update:mode': [value: ControlMode] }>()

const t = computed(() => ({
  auto: 'Auto',
  manual: 'Man',
  cascade: 'Cas',
  pv: 'PV',
  sp: 'SP',
  out: 'OUT',
  deviation: 'Dev',
  high: 'High',
  low: 'Low',
  ...props.labels,
}))
const pvPct = computed(() => toFraction(props.pv, props.min, props.max) * 100)
const spPct = computed(() => toFraction(props.sp, props.min, props.max) * 100)
const outPct = computed(() => clamp(props.out, 0, 100))
const deviation = computed(() => props.pv - props.sp)
const alarm = computed(() => {
  if (props.alarmHigh !== null && props.pv >= props.alarmHigh) return 'high'
  if (props.alarmLow !== null && props.pv <= props.alarmLow) return 'low'
  return null
})
const modes = computed<ControlMode[]>(() => (props.allowCascade ? ['manual', 'auto', 'cascade'] : ['manual', 'auto']))
// Rounds away floating point noise of repeated increments
const round = (v: number) => Number(v.toFixed(6))

function changeSp(direction: 1 | -1): void {
  emit('update:sp', round(clamp(props.sp + direction * props.step, props.min, props.max)))
}
function changeOut(direction: 1 | -1): void {
  emit('update:out', round(clamp(props.out + direction * props.step * 2, 0, 100)))
}
const markerStyle = (pct: number) => ({ bottom: `${clamp(pct, 0, 100)}%` })
</script>

<template>
  <section class="pid" :class="[`pid--${mode}`, alarm ? 'pid--alarm' : '']" :aria-label="`${tag} ${label}`">
    <header class="pid__head">
      <strong class="pid__tag">{{ tag }}</strong>
      <span v-if="label" class="pid__label">{{ label }}</span>
      <span class="pid__mode" data-testid="pid-mode">{{ t[mode] }}</span>
    </header>

    <div class="pid__main">
      <div class="pid__scale" role="presentation">
        <span>{{ formatNumber(max, 0, locale) }}</span>
        <span>{{ formatNumber(min, 0, locale) }}</span>
      </div>
      <div class="pid__bar" role="presentation">
        <span class="pid__pv" :style="{ height: `${pvPct}%` }" />
        <i class="pid__sp-marker" :style="markerStyle(spPct)" />
        <i v-if="alarmHigh !== null" class="pid__limit" :style="markerStyle(toFraction(alarmHigh, min, max) * 100)" />
        <i v-if="alarmLow !== null" class="pid__limit" :style="markerStyle(toFraction(alarmLow, min, max) * 100)" />
      </div>
      <dl class="pid__values">
        <dt>{{ t.pv }}</dt>
        <dd class="pid__pv-value" data-testid="pid-pv">{{ formatNumber(pv, decimals, locale) }} <small>{{ unit }}</small></dd>
        <dt>{{ t.sp }}</dt>
        <dd data-testid="pid-sp">{{ formatNumber(sp, decimals, locale) }} <small>{{ unit }}</small></dd>
        <dt>{{ t.out }}</dt>
        <dd data-testid="pid-out">{{ formatNumber(outPct, 1, locale) }} <small>%</small></dd>
        <dt>{{ t.deviation }}</dt>
        <dd>{{ deviation > 0 ? '+' : '' }}{{ formatNumber(deviation, decimals, locale) }}</dd>
      </dl>
    </div>

    <div class="pid__out" role="presentation"><span :style="{ width: `${outPct}%` }" /></div>
    <div v-if="alarm" class="pid__alarm">{{ t[alarm] }}</div>

    <footer v-if="editable" class="pid__controls">
      <div class="pid__modes" role="group">
        <button
          v-for="m in modes"
          :key="m"
          type="button"
          :aria-pressed="mode === m"
          :class="{ 'pid__btn--on': mode === m }"
          class="pid__btn"
          :data-testid="`pid-mode-${m}`"
          @click="emit('update:mode', m)"
        >
          {{ t[m] }}
        </button>
      </div>
      <div class="pid__adjust" role="group" :aria-label="mode === 'manual' ? t.out : t.sp">
        <button type="button" class="pid__btn" :disabled="mode === 'cascade'" data-testid="pid-down" @click="mode === 'manual' ? changeOut(-1) : changeSp(-1)">
          <span class="mdi mdi-minus" />
        </button>
        <span class="pid__target">{{ mode === 'manual' ? t.out : t.sp }}</span>
        <button type="button" class="pid__btn" :disabled="mode === 'cascade'" data-testid="pid-up" @click="mode === 'manual' ? changeOut(1) : changeSp(1)">
          <span class="mdi mdi-plus" />
        </button>
      </div>
    </footer>
  </section>
</template>

<style scoped>
.pid {
  display: inline-flex;
  flex-direction: column;
  gap: 8px;
  width: 220px;
  padding: 10px 12px;
  border-radius: 6px;
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.15);
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-size: 0.8125rem;
  --pid-pv: rgb(var(--v-theme-primary, 25, 118, 210));
}
.pid--alarm {
  border-color: rgb(var(--v-theme-error, 176, 0, 32));
}
.pid__head {
  display: flex;
  align-items: baseline;
  gap: 6px;
}
.pid__label {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  opacity: 0.75;
}
.pid__mode {
  margin-left: auto;
  font-size: 0.6875rem;
  text-transform: uppercase;
  padding: 0 4px;
  border-radius: 3px;
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.3);
}
.pid--manual .pid__mode {
  color: rgb(var(--v-theme-warning, 251, 140, 0));
  border-color: currentColor;
}
.pid--cascade .pid__mode {
  color: rgb(var(--v-theme-info, 33, 150, 243));
  border-color: currentColor;
}
.pid__main {
  display: grid;
  grid-template-columns: auto 18px 1fr;
  gap: 8px;
  height: 120px;
}
.pid__scale {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  font-size: 0.6875rem;
  opacity: 0.6;
  font-variant-numeric: tabular-nums;
}
.pid__bar {
  position: relative;
  border-radius: 2px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.1);
}
.pid__pv {
  position: absolute;
  inset: auto 0 0 0;
  border-radius: 2px;
  background: var(--pid-pv);
  transition: height 0.4s;
}
.pid--alarm .pid__pv {
  background: rgb(var(--v-theme-error, 176, 0, 32));
}
.pid__sp-marker {
  position: absolute;
  left: -5px;
  right: -5px;
  height: 0;
  border-top: 2px solid rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.pid__limit {
  position: absolute;
  left: 0;
  right: 0;
  height: 0;
  border-top: 1px dashed rgb(var(--v-theme-error, 176, 0, 32));
}
.pid__values {
  display: grid;
  grid-template-columns: auto 1fr;
  align-content: center;
  gap: 2px 8px;
  margin: 0;
}
.pid__values dt {
  opacity: 0.65;
}
.pid__values dd {
  margin: 0;
  text-align: right;
  font-variant-numeric: tabular-nums;
}
.pid__values small {
  opacity: 0.7;
}
.pid__pv-value {
  font-size: 1.125rem;
  font-weight: 600;
}
.pid__out {
  height: 6px;
  border-radius: 3px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.1);
}
.pid__out span {
  display: block;
  height: 100%;
  border-radius: 3px;
  background: rgb(var(--v-theme-secondary, 72, 169, 166));
  transition: width 0.4s;
}
.pid__alarm {
  color: rgb(var(--v-theme-error, 176, 0, 32));
  font-weight: 600;
}
.pid__controls {
  display: flex;
  justify-content: space-between;
  gap: 8px;
}
.pid__modes,
.pid__adjust {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
.pid__btn {
  min-width: 30px;
  height: 26px;
  padding: 0 6px;
  border-radius: 4px;
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.25);
  background: transparent;
  color: inherit;
  font: inherit;
  font-size: 0.75rem;
  cursor: pointer;
}
.pid__btn:disabled {
  opacity: 0.4;
  cursor: default;
}
.pid__btn--on {
  background: rgb(var(--v-theme-primary, 25, 118, 210));
  border-color: rgb(var(--v-theme-primary, 25, 118, 210));
  color: rgb(var(--v-theme-on-primary, 255, 255, 255));
}
.pid__btn:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
  outline-offset: 1px;
}
.pid__target {
  font-size: 0.6875rem;
  opacity: 0.7;
}
</style>
