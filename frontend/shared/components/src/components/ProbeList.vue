<script setup lang="ts">
import { computed } from 'vue'
import type { ProbeInfo } from '../types'
import { formatNumber } from '../utils/math'
import Sparkline from './Sparkline.vue'

const props = withDefaults(
  defineProps<{
    probes: readonly ProbeInfo[]
    /** Latency above this value is shown as warning (ms) */
    warnLatency?: number
    locale?: string
    labels?: Partial<{ ok: string; failed: string; pending: string; availability: string; empty: string }>
  }>(),
  { warnLatency: 150, locale: undefined, labels: () => ({}) },
)

const t = computed(() => ({
  ok: 'Reachable',
  failed: 'Unreachable',
  pending: 'Not checked yet',
  availability: 'Availability',
  empty: 'No probe targets configured',
  ...props.labels,
}))
function state(p: ProbeInfo): 'ok' | 'warning' | 'error' | 'pending' {
  if (p.ok === null) return 'pending'
  if (!p.ok) return 'error'
  return (p.latencyMs ?? 0) > props.warnLatency ? 'warning' : 'ok'
}
const latencies = (p: ProbeInfo) => p.history.map((h) => (h.latencyMs === null ? Number.NaN : h.latencyMs))
</script>

<template>
  <div class="probes">
    <p v-if="!probes.length" class="probes__empty">{{ t.empty }}</p>
    <div v-for="p in probes" :key="p.name" class="probes__row" :data-testid="`probe-${p.name}`">
      <span class="probes__led" :class="`probes__led--${state(p)}`" aria-hidden="true" />
      <div class="probes__target">
        <strong>{{ p.name }}</strong>
        <span class="probes__muted">{{ p.host }}:{{ p.port }}</span>
      </div>
      <div class="probes__latency">
        <template v-if="p.ok">{{ formatNumber(p.latencyMs ?? 0, 1, locale) }} ms</template>
        <template v-else-if="p.ok === false">{{ t.failed }}<span v-if="p.error" class="probes__muted"> ({{ p.error }})</span></template>
        <template v-else>{{ t.pending }}</template>
      </div>
      <Sparkline :values="latencies(p)" :width="120" :height="28" :min="0" :label="p.name" color="primary" />
      <span class="probes__muted probes__avail">
        <template v-if="p.availability !== null && p.availability !== undefined">
          {{ t.availability }} {{ formatNumber(p.availability * 100, 1, locale) }} %
        </template>
      </span>
    </div>
  </div>
</template>

<style scoped>
.probes {
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-variant-numeric: tabular-nums;
}
.probes__empty {
  margin: 0;
  opacity: 0.65;
}
.probes__row {
  display: grid;
  grid-template-columns: 10px minmax(110px, 1fr) minmax(100px, auto) 120px auto;
  align-items: center;
  gap: 12px;
  padding: 6px 0;
  border-bottom: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
  font-size: 0.8125rem;
}
.probes__row:last-child {
  border-bottom: 0;
}
.probes__led {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}
.probes__led--ok {
  background: rgb(var(--v-theme-success, 76, 175, 80));
}
.probes__led--warning {
  background: rgb(var(--v-theme-warning, 251, 140, 0));
}
.probes__led--error {
  background: rgb(var(--v-theme-error, 176, 0, 32));
}
.probes__led--pending {
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.25);
}
.probes__target {
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.probes__muted {
  opacity: 0.6;
}
.probes__avail {
  text-align: right;
  white-space: nowrap;
}
@media (max-width: 700px) {
  .probes__row {
    grid-template-columns: 10px 1fr 110px;
  }
  .probes__row > :nth-child(4),
  .probes__avail {
    display: none;
  }
}
</style>
