<script setup lang="ts">
import { computed } from 'vue'
import type { HistoryBucket, HistoryState } from '../types'
import { formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    buckets: HistoryBucket[]
    label?: string
    height?: number
    /** Start and end labels below the bar, e.g. "24 h ago" / "now" */
    startLabel?: string
    endLabel?: string
    availabilityLabel?: string
    locale?: string
  }>(),
  { label: '', height: 28, startLabel: '', endLabel: '', availabilityLabel: 'Availability', locale: undefined },
)

const STATE_TEXT: Record<HistoryState, string> = { ok: 'ok', warning: 'degraded', error: 'down', unknown: 'no data' }

/** Share of buckets without outage among the buckets with data. */
const availability = computed(() => {
  const known = props.buckets.filter((b) => b.state !== 'unknown')
  if (known.length === 0) return null
  return (known.filter((b) => b.state !== 'error').length / known.length) * 100
})
</script>

<template>
  <div class="history">
    <div class="history__head">
      <span class="history__label">{{ label }}</span>
      <span v-if="availability !== null" class="history__availability" data-testid="history-availability">
        {{ availabilityLabel }} {{ formatNumber(availability, availability === 100 ? 0 : 2, locale) }} %
      </span>
    </div>
    <div class="history__bar" role="list" :aria-label="label || availabilityLabel" :style="{ height: `${height}px` }">
      <span
        v-for="(b, i) in buckets"
        :key="i"
        role="listitem"
        class="history__bucket"
        :class="`history__bucket--${b.state}`"
        :title="`${b.label}: ${b.note ?? STATE_TEXT[b.state]}`"
        :aria-label="`${b.label}: ${b.note ?? STATE_TEXT[b.state]}`"
      />
    </div>
    <div v-if="startLabel || endLabel" class="history__axis">
      <span>{{ startLabel }}</span>
      <span>{{ endLabel }}</span>
    </div>
  </div>
</template>

<style scoped>
.history {
  display: flex;
  flex-direction: column;
  gap: 4px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.history__head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  font-size: 0.8125rem;
}
.history__availability {
  font-variant-numeric: tabular-nums;
  opacity: 0.7;
}
.history__bar {
  display: flex;
  gap: 2px;
}
.history__bucket {
  flex: 1 1 0;
  min-width: 2px;
  border-radius: 1px;
}
.history__bucket--ok {
  background: rgb(var(--v-theme-success, 76, 175, 80));
}
.history__bucket--warning {
  background: rgb(var(--v-theme-warning, 251, 140, 0));
}
.history__bucket--error {
  background: rgb(var(--v-theme-error, 176, 0, 32));
}
.history__bucket--unknown {
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.12);
}
.history__axis {
  display: flex;
  justify-content: space-between;
  font-size: 0.75rem;
  opacity: 0.55;
}
</style>
