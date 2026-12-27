<script setup lang="ts">
import { computed } from 'vue'
import { formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    /** Temperatures of the hot (primary) and cold (secondary) circuit */
    hotIn: number
    hotOut: number
    coldIn: number
    coldOut: number
    unit?: string
    decimals?: number
    active?: boolean
    width?: number
    label?: string
    locale?: string
    labels?: Partial<Record<'hot' | 'cold' | 'efficiency' | 'inlet' | 'outlet', string>>
  }>(),
  { unit: '°C', decimals: 1, active: true, width: 300, label: '', locale: undefined, labels: () => ({}) },
)

const t = computed(() => ({ hot: 'Primary', cold: 'Secondary', efficiency: 'Efficiency', inlet: 'in', outlet: 'out', ...props.labels }))
const fmt = (v: number) => `${formatNumber(v, props.decimals, props.locale)} ${props.unit}`
const hotDelta = computed(() => props.hotIn - props.hotOut)
const coldDelta = computed(() => props.coldOut - props.coldIn)
/** Thermal effectiveness on the cold side: share of the maximum possible temperature rise */
const efficiency = computed(() => {
  const span = props.hotIn - props.coldIn
  return span > 0 ? Math.max(0, Math.min(1, coldDelta.value / span)) : null
})
</script>

<template>
  <figure class="hx" :class="{ 'hx--active': active }" role="img" :aria-label="`${label || 'Heat exchanger'}: ${fmt(hotIn)} → ${fmt(coldOut)}`">
    <figcaption v-if="label" class="hx__label">{{ label }}</figcaption>
    <svg viewBox="0 0 300 150" :width="width" :height="(width * 150) / 300">
      <!-- Shell -->
      <rect x="70" y="35" width="160" height="80" rx="40" class="hx__shell" />
      <!-- Tube bundle (zig-zag) carrying the hot medium -->
      <polyline points="70,75 95,50 120,100 145,50 170,100 195,50 230,75" class="hx__tube" />
      <!-- Hot circuit: left in, right out -->
      <line x1="10" y1="75" x2="70" y2="75" class="hx__pipe hx__pipe--hot" />
      <line x1="230" y1="75" x2="290" y2="75" class="hx__pipe hx__pipe--hot hx__pipe--out" />
      <!-- Cold circuit: shell side, counter flow (enters bottom right, leaves top left) -->
      <line x1="200" y1="145" x2="200" y2="115" class="hx__pipe hx__pipe--cold" />
      <line x1="100" y1="35" x2="100" y2="5" class="hx__pipe hx__pipe--cold hx__pipe--out" />
      <text x="10" y="66" class="hx__t hx__t--hot" data-testid="hx-hot-in">{{ fmt(hotIn) }}</text>
      <text x="290" y="66" class="hx__t hx__t--hot hx__t--end">{{ fmt(hotOut) }}</text>
      <text x="208" y="142" class="hx__t hx__t--cold">{{ fmt(coldIn) }}</text>
      <text x="108" y="14" class="hx__t hx__t--cold" data-testid="hx-cold-out">{{ fmt(coldOut) }}</text>
    </svg>
    <dl class="hx__values">
      <div>
        <dt>{{ t.hot }}</dt>
        <dd>Δ {{ formatNumber(hotDelta, decimals, locale) }} K</dd>
      </div>
      <div>
        <dt>{{ t.cold }}</dt>
        <dd>Δ {{ formatNumber(coldDelta, decimals, locale) }} K</dd>
      </div>
      <div>
        <dt>{{ t.efficiency }}</dt>
        <dd data-testid="hx-efficiency">{{ efficiency === null ? '–' : `${formatNumber(efficiency * 100, 0, locale)} %` }}</dd>
      </div>
    </dl>
  </figure>
</template>

<style scoped>
.hx {
  margin: 0;
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  --hx-hot: rgb(var(--v-theme-error, 176, 0, 32));
  --hx-cold: rgb(var(--v-theme-info, 33, 150, 243));
  --hx-line: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.5);
}
.hx__label {
  font-size: 0.8125rem;
  align-self: flex-start;
}
.hx__shell {
  fill: none;
  stroke: var(--hx-line);
  stroke-width: 2.5;
}
.hx__tube {
  fill: none;
  stroke: var(--hx-line);
  stroke-width: 2;
  stroke-linejoin: round;
}
.hx--active .hx__tube {
  stroke: var(--hx-hot);
}
.hx__pipe {
  stroke-width: 5;
  stroke: var(--hx-line);
}
.hx--active .hx__pipe--hot {
  stroke: var(--hx-hot);
}
.hx--active .hx__pipe--cold {
  stroke: var(--hx-cold);
}
.hx--active .hx__pipe--out {
  opacity: 0.6;
}
.hx__t {
  font-size: 12px;
  fill: currentColor;
  font-variant-numeric: tabular-nums;
}
.hx__t--end {
  text-anchor: end;
}
.hx--active .hx__t--hot {
  fill: var(--hx-hot);
}
.hx--active .hx__t--cold {
  fill: var(--hx-cold);
}
.hx__values {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 2px 16px;
  margin: 0;
  font-size: 0.8125rem;
}
.hx__values div {
  display: flex;
  gap: 6px;
  white-space: nowrap;
}
.hx__values dt {
  opacity: 0.65;
}
.hx__values dd {
  margin: 0;
  font-variant-numeric: tabular-nums;
}
</style>
