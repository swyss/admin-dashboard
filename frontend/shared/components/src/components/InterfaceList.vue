<script setup lang="ts">
import { computed } from 'vue'
import type { InterfaceInfo } from '../types'
import { formatBitRate, formatBytes } from '../utils/format'

const props = withDefaults(
  defineProps<{
    interfaces: readonly InterfaceInfo[]
    /** Hide loopback and down interfaces without traffic */
    compact?: boolean
    locale?: string
    labels?: Partial<{ up: string; down: string; rx: string; tx: string; errors: string; empty: string }>
  }>(),
  { compact: false, locale: undefined, labels: () => ({}) },
)

const t = computed(() => ({ up: 'Up', down: 'Down', rx: 'In', tx: 'Out', errors: 'Errors', empty: 'No interfaces', ...props.labels }))
const rows = computed(() =>
  props.interfaces.filter((i) => !props.compact || (i.name !== 'lo' && (i.isUp || (i.rxBytes ?? 0) > 0))),
)
const primaryAddress = (i: InterfaceInfo) =>
  i.addresses.find((a) => a.family === 'ipv4')?.address ?? i.addresses.find((a) => a.family === 'ipv6')?.address ?? ''
const mac = (i: InterfaceInfo) => i.addresses.find((a) => a.family === 'mac')?.address ?? ''
</script>

<template>
  <div class="ifaces">
    <p v-if="!rows.length" class="ifaces__empty">{{ t.empty }}</p>
    <div v-for="i in rows" :key="i.name" class="ifaces__row" :data-testid="`iface-${i.name}`">
      <span class="ifaces__state" :class="i.isUp ? 'ifaces__state--up' : 'ifaces__state--down'">{{ i.isUp ? t.up : t.down }}</span>
      <div class="ifaces__name">
        <strong>{{ i.name }}</strong>
        <span>{{ primaryAddress(i) }}</span>
        <span class="ifaces__muted">{{ mac(i) }}<template v-if="i.speedMbps"> · {{ i.speedMbps }} Mbit/s</template></span>
      </div>
      <div class="ifaces__rate">
        <span>↓ {{ formatBitRate(i.rxRate, locale) }}</span>
        <span>↑ {{ formatBitRate(i.txRate, locale) }}</span>
      </div>
      <div class="ifaces__total ifaces__muted">
        <span>{{ t.rx }} {{ formatBytes(i.rxBytes ?? null, locale) }}</span>
        <span>{{ t.tx }} {{ formatBytes(i.txBytes ?? null, locale) }}</span>
        <span v-if="(i.errorsIn ?? 0) + (i.errorsOut ?? 0) > 0" class="ifaces__errors">
          {{ t.errors }} {{ (i.errorsIn ?? 0) + (i.errorsOut ?? 0) }}
        </span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.ifaces {
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-variant-numeric: tabular-nums;
}
.ifaces__empty {
  margin: 0;
  opacity: 0.65;
}
.ifaces__row {
  display: grid;
  grid-template-columns: 56px minmax(140px, 1.4fr) minmax(110px, 1fr) minmax(110px, 1fr);
  align-items: center;
  gap: 12px;
  padding: 8px 0;
  border-bottom: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
  font-size: 0.8125rem;
}
.ifaces__row:last-child {
  border-bottom: 0;
}
.ifaces__state {
  padding: 1px 6px;
  font-size: 0.6875rem;
  text-align: center;
  border-radius: 3px;
}
.ifaces__state--up {
  background: rgba(var(--v-theme-success, 76, 175, 80), 0.18);
}
.ifaces__state--down {
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.08);
}
.ifaces__name,
.ifaces__rate,
.ifaces__total {
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.ifaces__name span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.ifaces__muted {
  opacity: 0.6;
}
.ifaces__errors {
  color: rgb(var(--v-theme-error, 176, 0, 32));
  opacity: 1;
}
@media (max-width: 600px) {
  .ifaces__row {
    grid-template-columns: 56px 1fr;
  }
}
</style>
