<script setup lang="ts">
import { computed, ref } from 'vue'
import type { ProcessRow } from '../types'
import { formatBytes } from '../utils/format'
import { formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    processes: readonly ProcessRow[]
    locale?: string
    labels?: Partial<{ pid: string; name: string; cpu: string; memory: string; rss: string; empty: string }>
  }>(),
  { locale: undefined, labels: () => ({}) },
)

const t = computed(() => ({ pid: 'PID', name: 'Process', cpu: 'CPU', memory: 'Memory', rss: 'RSS', empty: 'No processes', ...props.labels }))
type SortKey = 'cpuPercent' | 'memoryPercent' | 'name' | 'pid'
const sortKey = ref<SortKey>('cpuPercent')
const rows = computed(() =>
  props.processes.slice().sort((a, b) => {
    const key = sortKey.value
    if (key === 'name') return a.name.localeCompare(b.name)
    if (key === 'pid') return a.pid - b.pid
    return b[key] - a[key]
  }),
)
const columns: { key: SortKey; label: () => string; numeric: boolean }[] = [
  { key: 'pid', label: () => t.value.pid, numeric: true },
  { key: 'name', label: () => t.value.name, numeric: false },
  { key: 'cpuPercent', label: () => t.value.cpu, numeric: true },
  { key: 'memoryPercent', label: () => t.value.memory, numeric: true },
]
</script>

<template>
  <p v-if="!processes.length" class="procs__empty">{{ t.empty }}</p>
  <table v-else class="procs">
    <thead>
      <tr>
        <th v-for="c in columns" :key="c.key" scope="col" :class="{ 'procs__num': c.numeric }" :aria-sort="sortKey === c.key ? 'descending' : 'none'">
          <button type="button" class="procs__sort" :data-testid="`sort-${c.key}`" @click="sortKey = c.key">{{ c.label() }}</button>
        </th>
        <th scope="col" class="procs__num">{{ t.rss }}</th>
      </tr>
    </thead>
    <tbody>
      <tr v-for="p in rows" :key="p.pid">
        <td class="procs__num">{{ p.pid }}</td>
        <td class="procs__name">{{ p.name }}</td>
        <td class="procs__num">{{ formatNumber(p.cpuPercent, 1, locale) }} %</td>
        <td class="procs__num">{{ formatNumber(p.memoryPercent, 1, locale) }} %</td>
        <td class="procs__num">{{ formatBytes(p.memoryRss ?? null, locale) }}</td>
      </tr>
    </tbody>
  </table>
</template>

<style scoped>
.procs {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.8125rem;
  font-variant-numeric: tabular-nums;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.procs th,
.procs td {
  padding: 4px 8px;
  border-bottom: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
  text-align: left;
}
.procs__num {
  text-align: right !important;
}
.procs__name {
  max-width: 220px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.procs__sort {
  padding: 0;
  font: inherit;
  font-weight: 500;
  color: inherit;
  background: none;
  border: 0;
  cursor: pointer;
  opacity: 0.7;
}
th[aria-sort='descending'] .procs__sort {
  opacity: 1;
  text-decoration: underline;
}
.procs__empty {
  margin: 0;
  opacity: 0.65;
}
</style>
