<script setup lang="ts">
import { computed } from 'vue'
import { clamp } from '../utils/math'

const props = withDefaults(defineProps<{ level: number; low?: number; showValue?: boolean; label?: string }>(), {
  low: 20,
  showValue: true,
  label: 'Battery',
})
const pct = computed(() => Math.round(clamp(props.level, 0, 100)))
const icon = computed(() => {
  if (pct.value >= 95) return 'mdi-battery'
  if (pct.value < 5) return 'mdi-battery-outline'
  return `mdi-battery-${Math.max(10, Math.floor(pct.value / 10) * 10)}`
})
const state = computed(() => (pct.value <= props.low / 2 ? 'critical' : pct.value <= props.low ? 'low' : 'ok'))
</script>

<template>
  <span class="battery" :class="`battery--${state}`" role="img" :aria-label="`${label} ${pct} %`" data-testid="battery">
    <span class="mdi" :class="icon" aria-hidden="true" />
    <span v-if="showValue" class="battery__value">{{ pct }} %</span>
  </span>
</template>

<style scoped>
.battery {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  font-size: 0.75rem;
  font-variant-numeric: tabular-nums;
  color: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.75);
}
.battery .mdi {
  font-size: 16px;
}
.battery--low {
  color: rgb(var(--v-theme-warning, 251, 140, 0));
}
.battery--critical {
  color: rgb(var(--v-theme-error, 176, 0, 32));
}
</style>
