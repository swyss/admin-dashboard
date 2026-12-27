<script setup lang="ts">
import { computed } from 'vue'
import type { ControlMode } from '../types'
import { clamp, formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    /** Valve position in percent (0 = closed) */
    position?: number
    /** Requested position; shown when it differs from the actual position */
    setpoint?: number | null
    mode?: ControlMode
    fault?: boolean
    /** Safety position on loss of air / power */
    failPosition?: 'closed' | 'open'
    size?: number
    label?: string
    locale?: string
    labels?: Partial<Record<ControlMode | 'open' | 'closed' | 'fault' | 'setpoint' | 'failClosed' | 'failOpen', string>>
  }>(),
  {
    position: 0,
    setpoint: null,
    mode: 'auto',
    fault: false,
    failPosition: 'closed',
    size: 140,
    label: '',
    locale: undefined,
    labels: () => ({}),
  },
)

const t = computed(() => ({
  auto: 'Auto',
  manual: 'Manual',
  cascade: 'Cascade',
  open: 'open',
  closed: 'closed',
  fault: 'Fault',
  setpoint: 'SP',
  failClosed: 'FC',
  failOpen: 'FO',
  ...props.labels,
}))
const pos = computed(() => clamp(props.position, 0, 100))
const tone = computed(() => (props.fault ? 'fault' : pos.value > 0.5 ? 'open' : 'closed'))
const deviation = computed(() => props.setpoint !== null && Math.abs(props.setpoint - pos.value) >= 2)
const stateText = computed(() => (props.fault ? t.value.fault : pos.value > 0.5 ? t.value.open : t.value.closed))
// Stem travel: closed = stem down
const stemY = computed(() => 30 - (pos.value / 100) * 10)
</script>

<template>
  <figure class="cvalve" :class="`cvalve--${tone}`" role="img" :aria-label="`${label || 'Valve'}: ${stateText} ${formatNumber(pos, 0, locale)} %`">
    <svg viewBox="0 0 160 110" :width="size" :height="(size * 110) / 160">
      <line x1="0" y1="72" x2="52" y2="72" class="cvalve__pipe" />
      <line x1="108" y1="72" x2="160" y2="72" class="cvalve__pipe" />
      <!-- Diaphragm actuator -->
      <path d="M 58 22 Q 80 2 102 22 Z" class="cvalve__actuator" />
      <line x1="80" :y1="stemY" x2="80" y2="72" class="cvalve__stem" />
      <!-- Globe valve body (bow tie) -->
      <path d="M 52 54 L 80 72 L 52 90 Z M 108 54 L 80 72 L 108 90 Z" class="cvalve__body" :style="{ '--cvalve-fill': (0.15 + (pos / 100) * 0.85).toFixed(2) }" />
      <text x="128" y="20" class="cvalve__fail">{{ failPosition === 'closed' ? t.failClosed : t.failOpen }}</text>
    </svg>
    <div class="cvalve__bar" role="presentation">
      <span class="cvalve__fill" :style="{ width: `${pos}%` }" />
      <span v-if="setpoint !== null" class="cvalve__sp" :style="{ left: `${clamp(setpoint, 0, 100)}%` }" />
    </div>
    <figcaption class="cvalve__caption">
      <span v-if="label" class="cvalve__label">{{ label }}</span>
      <span class="cvalve__value" data-testid="valve-position">{{ formatNumber(pos, 0, locale) }} %</span>
      <span v-if="setpoint !== null" class="cvalve__setpoint" :class="{ 'cvalve__setpoint--dev': deviation }">
        {{ t.setpoint }} {{ formatNumber(setpoint, 0, locale) }} %
      </span>
      <span class="cvalve__mode" :class="`cvalve__mode--${mode}`">{{ fault ? t.fault : t[mode] }}</span>
    </figcaption>
  </figure>
</template>

<style scoped>
.cvalve {
  margin: 0;
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  --cv-color: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.55);
}
.cvalve--open {
  --cv-color: rgb(var(--v-theme-success, 76, 175, 80));
}
.cvalve--fault {
  --cv-color: rgb(var(--v-theme-error, 176, 0, 32));
}
.cvalve__pipe {
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.35);
  stroke-width: 4;
}
.cvalve__actuator,
.cvalve__stem {
  fill: none;
  stroke: var(--cv-color);
  stroke-width: 2.5;
  stroke-linejoin: round;
}
.cvalve__body {
  stroke: var(--cv-color);
  stroke-width: 2.5;
  stroke-linejoin: round;
  fill: var(--cv-color);
  fill-opacity: var(--cvalve-fill);
}
.cvalve--closed .cvalve__body {
  fill-opacity: 0;
}
.cvalve__fail {
  font-size: 12px;
  fill: currentColor;
  opacity: 0.6;
}
.cvalve__bar {
  position: relative;
  width: 70%;
  height: 6px;
  border-radius: 3px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.12);
}
.cvalve__fill {
  position: absolute;
  inset: 0 auto 0 0;
  border-radius: 3px;
  background: var(--cv-color);
  transition: width 0.4s;
}
.cvalve__sp {
  position: absolute;
  top: -3px;
  width: 2px;
  height: 12px;
  margin-left: -1px;
  background: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.cvalve__caption {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  align-items: baseline;
  gap: 2px 8px;
  font-size: 0.8125rem;
}
.cvalve__value {
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.cvalve__setpoint {
  font-size: 0.75rem;
  opacity: 0.7;
}
.cvalve__setpoint--dev {
  color: rgb(var(--v-theme-warning, 251, 140, 0));
  opacity: 1;
}
.cvalve__mode {
  font-size: 0.6875rem;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  padding: 0 4px;
  border-radius: 3px;
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.3);
}
.cvalve__mode--manual {
  border-color: rgb(var(--v-theme-warning, 251, 140, 0));
  color: rgb(var(--v-theme-warning, 251, 140, 0));
}
.cvalve--fault .cvalve__mode {
  border-color: rgb(var(--v-theme-error, 176, 0, 32));
  color: rgb(var(--v-theme-error, 176, 0, 32));
}
</style>
