<script setup lang="ts">
import { computed } from 'vue'
import { formatBytes } from '../utils/format'
import { formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    total: number
    used: number
    swapTotal?: number
    swapUsed?: number
    locale?: string
    labels?: Partial<{ memory: string; swap: string; used: string; free: string }>
  }>(),
  { swapTotal: 0, swapUsed: 0, locale: undefined, labels: () => ({}) },
)

const t = computed(() => ({ memory: 'Memory', swap: 'Swap', used: 'used', free: 'free', ...props.labels }))
const pct = (used: number, total: number) => (total > 0 ? Math.min(100, (used / total) * 100) : 0)
const rows = computed(() => [
  { key: 'memory', label: t.value.memory, used: props.used, total: props.total },
  ...(props.swapTotal > 0 ? [{ key: 'swap', label: t.value.swap, used: props.swapUsed, total: props.swapTotal }] : []),
])
const tone = (p: number) => (p >= 90 ? 'error' : p >= 75 ? 'warning' : 'ok')
</script>

<template>
  <div class="mem">
    <div v-for="r in rows" :key="r.key" class="mem__row" :data-testid="`mem-${r.key}`">
      <div class="mem__head">
        <span>{{ r.label }}</span>
        <span class="mem__value">
          {{ formatBytes(r.used, locale) }} / {{ formatBytes(r.total, locale) }} ({{ formatNumber(pct(r.used, r.total), 0, locale) }} %)
        </span>
      </div>
      <div class="mem__track">
        <span :class="`mem__fill--${tone(pct(r.used, r.total))}`" :style="{ width: `${pct(r.used, r.total)}%` }" />
      </div>
      <div class="mem__free">{{ formatBytes(Math.max(0, r.total - r.used), locale) }} {{ t.free }}</div>
    </div>
  </div>
</template>

<style scoped>
.mem {
  min-width: 260px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-variant-numeric: tabular-nums;
}
.mem__head {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  font-size: 0.8125rem;
}
.mem__value {
  opacity: 0.75;
}
.mem__track {
  height: 10px;
  margin-top: 4px;
  overflow: hidden;
  border-radius: 2px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.08);
}
.mem__track span {
  display: block;
  height: 100%;
}
.mem__fill--ok {
  background: rgb(var(--v-theme-primary, 25, 118, 210));
}
.mem__fill--warning {
  background: rgb(var(--v-theme-warning, 251, 140, 0));
}
.mem__fill--error {
  background: rgb(var(--v-theme-error, 176, 0, 32));
}
.mem__free {
  margin-top: 2px;
  font-size: 0.75rem;
  opacity: 0.55;
}
</style>
