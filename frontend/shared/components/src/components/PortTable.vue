<script setup lang="ts">
import { computed } from 'vue'
import type { PortInfo } from '../types'

const props = withDefaults(
  defineProps<{
    ports: readonly PortInfo[]
    /** Service names for well-known ports */
    services?: Record<number, string>
    labels?: Partial<{ port: string; protocol: string; address: string; service: string; empty: string; exposed: string }>
  }>(),
  {
    services: () => ({ 22: 'SSH', 53: 'DNS', 80: 'HTTP', 443: 'HTTPS', 5432: 'PostgreSQL', 6379: 'Redis', 8000: 'Backend', 8086: 'InfluxDB' }),
    labels: () => ({}),
  },
)

const t = computed(() => ({
  port: 'Port',
  protocol: 'Protocol',
  address: 'Address',
  service: 'Service',
  empty: 'No listening ports (or no permission)',
  exposed: 'all interfaces',
  ...props.labels,
}))
// Bound to all interfaces: reachable from the network (worth a look)
const exposed = (address: string) => address === '0.0.0.0' || address === '::'
</script>

<template>
  <p v-if="!ports.length" class="ports__empty">{{ t.empty }}</p>
  <table v-else class="ports">
    <thead>
      <tr>
        <th scope="col">{{ t.port }}</th>
        <th scope="col">{{ t.protocol }}</th>
        <th scope="col">{{ t.address }}</th>
        <th scope="col">{{ t.service }}</th>
      </tr>
    </thead>
    <tbody>
      <tr v-for="p in ports" :key="`${p.port}-${p.protocol}-${p.address}`">
        <td>{{ p.port }}</td>
        <td>{{ p.protocol.toUpperCase() }}</td>
        <td :class="{ 'ports__exposed': exposed(p.address) }">
          {{ p.address }}<template v-if="exposed(p.address)"> ({{ t.exposed }})</template>
        </td>
        <td>{{ services[p.port] ?? '' }}</td>
      </tr>
    </tbody>
  </table>
</template>

<style scoped>
.ports {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.8125rem;
  font-variant-numeric: tabular-nums;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.ports th {
  font-weight: 500;
  text-align: left;
  opacity: 0.65;
}
.ports th,
.ports td {
  padding: 4px 8px 4px 0;
  border-bottom: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
.ports__exposed {
  color: rgb(var(--v-theme-warning, 251, 140, 0));
}
.ports__empty {
  margin: 0;
  font-size: 0.875rem;
  opacity: 0.65;
}
</style>
