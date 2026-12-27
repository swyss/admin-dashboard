<script setup lang="ts">
import type { DiskInfo } from '../types'
import { formatBytes } from '../utils/format'
import { formatNumber } from '../utils/math'

withDefaults(defineProps<{ disks: readonly DiskInfo[]; warnAt?: number; errorAt?: number; locale?: string; emptyLabel?: string }>(), {
  warnAt: 80,
  errorAt: 92,
  locale: undefined,
  emptyLabel: 'No disks',
})
</script>

<template>
  <p v-if="!disks.length" class="disks__empty">{{ emptyLabel }}</p>
  <ul v-else class="disks" role="list">
    <li v-for="d in disks" :key="d.mountpoint" class="disks__row" :data-testid="`disk-${d.mountpoint}`">
      <div class="disks__head">
        <strong :title="d.device">{{ d.mountpoint }}</strong>
        <span class="disks__muted">{{ d.fstype }}</span>
        <span class="disks__value">{{ formatBytes(d.used, locale) }} / {{ formatBytes(d.total, locale) }}</span>
      </div>
      <div class="disks__track">
        <span
          :class="d.percent >= errorAt ? 'disks__fill--error' : d.percent >= warnAt ? 'disks__fill--warning' : 'disks__fill--ok'"
          :style="{ width: `${Math.min(100, d.percent)}%` }"
        />
      </div>
      <span class="disks__pct">{{ formatNumber(d.percent, 0, locale) }} %</span>
    </li>
  </ul>
</template>

<style scoped>
.disks {
  min-width: 260px;
  margin: 0;
  padding: 0;
  list-style: none;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-variant-numeric: tabular-nums;
}
.disks__empty {
  margin: 0;
  opacity: 0.65;
}
.disks__row {
  display: grid;
  grid-template-columns: 1fr 44px;
  gap: 2px 8px;
  padding: 6px 0;
  font-size: 0.8125rem;
}
.disks__head {
  display: flex;
  gap: 8px;
  grid-column: 1 / -1;
  min-width: 0;
}
.disks__muted {
  opacity: 0.55;
}
.disks__value {
  margin-left: auto;
  opacity: 0.75;
}
.disks__track {
  align-self: center;
  height: 8px;
  overflow: hidden;
  border-radius: 2px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.08);
}
.disks__track span {
  display: block;
  height: 100%;
}
.disks__fill--ok {
  background: rgb(var(--v-theme-primary, 25, 118, 210));
}
.disks__fill--warning {
  background: rgb(var(--v-theme-warning, 251, 140, 0));
}
.disks__fill--error {
  background: rgb(var(--v-theme-error, 176, 0, 32));
}
.disks__pct {
  text-align: right;
}
</style>
