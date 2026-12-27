<script setup lang="ts">
import { computed } from 'vue'
import type { StateCount } from '../types'

const props = withDefaults(
  defineProps<{
    states: readonly StateCount[]
    /** Display names for TCP states (e.g. ESTABLISHED) */
    stateLabels?: Record<string, string>
    labels?: Partial<{ total: string; empty: string }>
  }>(),
  { stateLabels: () => ({}), labels: () => ({}) },
)

const t = computed(() => ({ total: 'Total', empty: 'No connections', ...props.labels }))
const COLORS: Record<string, string> = {
  ESTABLISHED: 'var(--cs-ok)',
  LISTEN: 'var(--cs-primary)',
  TIME_WAIT: 'var(--cs-muted)',
  CLOSE_WAIT: 'var(--cs-warn)',
  SYN_SENT: 'var(--cs-info)',
  SYN_RECV: 'var(--cs-info)',
  FIN_WAIT1: 'var(--cs-muted)',
  FIN_WAIT2: 'var(--cs-muted)',
  LAST_ACK: 'var(--cs-warn)',
}
const total = computed(() => props.states.reduce((sum, s) => sum + s.count, 0))
const parts = computed(() =>
  props.states.map((s) => ({
    ...s,
    label: props.stateLabels[s.state] ?? s.state,
    share: total.value ? (s.count / total.value) * 100 : 0,
    color: COLORS[s.state] ?? 'var(--cs-other)',
  })),
)
</script>

<template>
  <div class="cstate">
    <p v-if="!total" class="cstate__empty">{{ t.empty }}</p>
    <template v-else>
      <div class="cstate__bar" role="img" :aria-label="parts.map((p) => `${p.label} ${p.count}`).join(', ')">
        <span v-for="p in parts" :key="p.state" :style="{ width: `${p.share}%`, background: p.color }" :title="`${p.label}: ${p.count}`" />
      </div>
      <ul class="cstate__legend" role="list">
        <li v-for="p in parts" :key="p.state">
          <span class="cstate__swatch" :style="{ background: p.color }" />{{ p.label }} <strong>{{ p.count }}</strong>
        </li>
        <li class="cstate__total">{{ t.total }} <strong>{{ total }}</strong></li>
      </ul>
    </template>
  </div>
</template>

<style scoped>
.cstate {
  --cs-ok: rgb(var(--v-theme-success, 76, 175, 80));
  --cs-primary: rgb(var(--v-theme-primary, 25, 118, 210));
  --cs-warn: rgb(var(--v-theme-warning, 251, 140, 0));
  --cs-info: rgb(var(--v-theme-info, 33, 150, 243));
  --cs-muted: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.35);
  --cs-other: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.6);
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.cstate__empty {
  margin: 0;
  opacity: 0.65;
}
.cstate__bar {
  display: flex;
  height: 12px;
  overflow: hidden;
  border-radius: 2px;
}
.cstate__legend {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 14px;
  margin: 8px 0 0;
  padding: 0;
  font-size: 0.75rem;
  list-style: none;
}
.cstate__swatch {
  display: inline-block;
  width: 10px;
  height: 10px;
  margin-right: 4px;
  border-radius: 2px;
  vertical-align: -1px;
}
.cstate__total {
  margin-left: auto;
}
</style>
