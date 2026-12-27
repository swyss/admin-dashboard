<script setup lang="ts">
import { computed, ref } from 'vue'
import type { DeviceKindName, DeviceNode, DeviceStatusName } from '../types'
import DeviceStatusChip from './DeviceStatusChip.vue'

const props = withDefaults(
  defineProps<{
    devices: readonly DeviceNode[]
    selectedId?: number | null
    /** Text filter on name, room and protocol */
    filter?: string
    kindLabels?: Partial<Record<DeviceKindName, string>>
    statusLabels?: Partial<Record<DeviceStatusName, string>>
    labels?: Partial<{ direct: string; empty: string }>
  }>(),
  { selectedId: null, filter: '', kindLabels: () => ({}), statusLabels: () => ({}), labels: () => ({}) },
)
const emit = defineEmits<{ select: [id: number] }>()

const t = computed(() => ({ direct: 'Direct (IP / MQTT)', empty: 'No devices', ...props.labels }))
const ICONS: Record<DeviceKindName, string> = {
  gateway: 'mdi-router-wireless',
  controller: 'mdi-tune-vertical',
  viewer: 'mdi-tablet-dashboard',
  sensor: 'mdi-thermometer',
  actuator: 'mdi-toggle-switch-outline',
}
const collapsed = ref<Set<number | 'direct'>>(new Set())

const matches = (d: DeviceNode) => {
  const q = props.filter.trim().toLowerCase()
  return !q || [d.name, d.room ?? '', d.protocol, d.kind].some((v) => v.toLowerCase().includes(q))
}
// Gateways with their devices, then everything connected directly
const groups = computed(() => {
  const gateways = props.devices.filter((d) => d.kind === 'gateway')
  const byGateway = (id: number | null) => props.devices.filter((d) => d.kind !== 'gateway' && d.gatewayId === id && matches(d))
  const result = gateways
    .map((g) => ({ key: g.id as number | 'direct', gateway: g as DeviceNode | null, children: byGateway(g.id) }))
    .filter((g) => matches(g.gateway!) || g.children.length > 0)
  const orphans = props.devices.filter(
    (d) => d.kind !== 'gateway' && (d.gatewayId === null || !gateways.some((g) => g.id === d.gatewayId)) && matches(d),
  )
  if (orphans.length) result.push({ key: 'direct', gateway: null, children: orphans })
  return result
})
function toggle(key: number | 'direct'): void {
  const next = new Set(collapsed.value)
  if (next.has(key)) next.delete(key)
  else next.add(key)
  collapsed.value = next
}
</script>

<template>
  <div class="dtree" role="tree">
    <p v-if="!groups.length" class="dtree__empty">{{ t.empty }}</p>
    <div v-for="g in groups" :key="g.key" class="dtree__group" role="group">
      <div
        class="dtree__item dtree__item--gateway"
        :class="{ 'dtree__item--selected': g.gateway && g.gateway.id === selectedId }"
        role="treeitem"
        :aria-expanded="!collapsed.has(g.key)"
        :aria-selected="g.gateway?.id === selectedId"
      >
        <button type="button" class="dtree__toggle mdi" :class="collapsed.has(g.key) ? 'mdi-chevron-right' : 'mdi-chevron-down'" :aria-label="`toggle ${g.gateway?.name ?? t.direct}`" @click="toggle(g.key)" />
        <template v-if="g.gateway">
          <button type="button" class="dtree__label" :data-testid="`tree-${g.gateway.id}`" @click="emit('select', g.gateway.id)">
            <span class="mdi" :class="ICONS.gateway" aria-hidden="true" />
            <strong>{{ g.gateway.name }}</strong>
            <span class="dtree__meta">{{ g.gateway.protocol }} · {{ g.children.length }}</span>
          </button>
          <DeviceStatusChip :status="g.gateway.status" :labels="statusLabels" />
        </template>
        <span v-else class="dtree__label dtree__label--static">
          <span class="mdi mdi-lan" aria-hidden="true" />
          <strong>{{ t.direct }}</strong>
          <span class="dtree__meta">{{ g.children.length }}</span>
        </span>
      </div>
      <template v-if="!collapsed.has(g.key)">
        <div
          v-for="d in g.children"
          :key="d.id"
          class="dtree__item dtree__item--child"
          :class="{ 'dtree__item--selected': d.id === selectedId }"
          role="treeitem"
          :aria-selected="d.id === selectedId"
        >
          <button type="button" class="dtree__label" :data-testid="`tree-${d.id}`" @click="emit('select', d.id)">
            <span class="mdi" :class="ICONS[d.kind]" aria-hidden="true" />
            <span>{{ d.name }}</span>
            <span class="dtree__meta">{{ kindLabels[d.kind] ?? d.kind }}<template v-if="d.room"> · {{ d.room }}</template></span>
          </button>
          <DeviceStatusChip :status="d.status" :labels="statusLabels" />
        </div>
      </template>
    </div>
  </div>
</template>

<style scoped>
.dtree {
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-size: 0.875rem;
}
.dtree__empty {
  margin: 0;
  opacity: 0.65;
}
.dtree__group + .dtree__group {
  margin-top: 4px;
  padding-top: 4px;
  border-top: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
.dtree__item {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 2px 4px;
  border-radius: 4px;
}
.dtree__item--child {
  padding-left: 28px;
}
.dtree__item--selected {
  background: rgba(var(--v-theme-primary, 25, 118, 210), 0.1);
}
.dtree__toggle {
  width: 22px;
  padding: 0;
  font-size: 18px;
  color: inherit;
  background: none;
  border: 0;
  cursor: pointer;
}
.dtree__label {
  display: flex;
  flex: 1;
  align-items: center;
  gap: 6px;
  min-width: 0;
  padding: 3px 0;
  font: inherit;
  color: inherit;
  text-align: left;
  background: none;
  border: 0;
  cursor: pointer;
}
.dtree__label--static {
  cursor: default;
}
.dtree__label > span:nth-child(2) {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.dtree__meta {
  font-size: 0.75rem;
  opacity: 0.55;
  white-space: nowrap;
}
</style>
