<script setup lang="ts">
import { computed } from 'vue'
import type { DatastoreInfo } from '../types'
import { formatBytes, formatDuration } from '../utils/format'
import { formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    stores: readonly DatastoreInfo[]
    /** Detail keys whose value is a byte count */
    byteKeys?: readonly string[]
    detailLabels?: Record<string, string>
    locale?: string
    labels?: Partial<{ ok: string; down: string; version: string; latency: string; uptime: string }>
  }>(),
  { byteKeys: () => ['size', 'memory'], detailLabels: () => ({}), locale: undefined, labels: () => ({}) },
)

const t = computed(() => ({ ok: 'Available', down: 'Unavailable', version: 'Version', latency: 'Latency', uptime: 'Uptime', ...props.labels }))
function detailValue(key: string, value: string): string {
  if (props.byteKeys.includes(key) && value !== '' && Number.isFinite(Number(value))) return formatBytes(Number(value), props.locale)
  if (key === 'hitRate' && value !== '') return `${formatNumber(Number(value) * 100, 1, props.locale)} %`
  return value || '–'
}
</script>

<template>
  <div class="stores">
    <section v-for="s in stores" :key="s.key" class="stores__card" :data-testid="`store-${s.key}`">
      <header class="stores__head">
        <span class="stores__led" :class="s.ok ? 'stores__led--ok' : 'stores__led--down'" aria-hidden="true" />
        <strong>{{ s.name }}</strong>
        <span class="stores__state">{{ s.ok ? t.ok : t.down }}</span>
      </header>
      <dl class="stores__facts">
        <div v-if="s.version">
          <dt>{{ t.version }}</dt>
          <dd>{{ s.version }}</dd>
        </div>
        <div v-if="s.latencyMs !== null && s.latencyMs !== undefined">
          <dt>{{ t.latency }}</dt>
          <dd>{{ formatNumber(s.latencyMs, 1, locale) }} ms</dd>
        </div>
        <div v-if="s.uptimeSeconds">
          <dt>{{ t.uptime }}</dt>
          <dd>{{ formatDuration(s.uptimeSeconds) }}</dd>
        </div>
        <div v-for="(value, key) in s.details ?? {}" :key="key">
          <dt>{{ detailLabels[key] ?? key }}</dt>
          <dd>{{ detailValue(String(key), value) }}</dd>
        </div>
      </dl>
    </section>
  </div>
</template>

<style scoped>
.stores {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 12px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.stores__card {
  padding: 10px 12px;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
  border-radius: 4px;
}
.stores__head {
  display: flex;
  align-items: center;
  gap: 8px;
}
.stores__led {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}
.stores__led--ok {
  background: rgb(var(--v-theme-success, 76, 175, 80));
}
.stores__led--down {
  background: rgb(var(--v-theme-error, 176, 0, 32));
}
.stores__state {
  margin-left: auto;
  font-size: 0.75rem;
  opacity: 0.65;
}
.stores__facts {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 4px 12px;
  margin: 8px 0 0;
  font-size: 0.8125rem;
  font-variant-numeric: tabular-nums;
}
.stores__facts > div {
  min-width: 0;
}
.stores__facts dt {
  font-size: 0.6875rem;
  opacity: 0.6;
}
.stores__facts dd {
  margin: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
