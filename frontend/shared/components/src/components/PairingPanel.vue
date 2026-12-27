<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import type { DeviceKindName, DiscoveredDevice } from '../types'

const props = withDefaults(
  defineProps<{
    gatewayName: string
    /** ISO time the pairing window closes; null: not active */
    expiresAt: string | null
    candidates: readonly DiscoveredDevice[]
    disabled?: boolean
    kindLabels?: Partial<Record<DeviceKindName, string>>
    labels?: Partial<{
      start: string
      stop: string
      waiting: string
      remaining: string
      inactive: string
      accept: string
      name: string
      room: string
      signal: string
    }>
  }>(),
  { disabled: false, kindLabels: () => ({}), labels: () => ({}) },
)
const emit = defineEmits<{ start: []; stop: []; accept: [candidateId: string, name: string, room: string] }>()

const t = computed(() => ({
  start: 'Start pairing',
  stop: 'Stop',
  waiting: 'Searching for devices … put the device into pairing mode.',
  remaining: '{s} s remaining',
  inactive: 'Pairing mode is off.',
  accept: 'Add',
  name: 'Name',
  room: 'Room',
  signal: 'Signal',
  ...props.labels,
}))
const now = ref(Date.now())
const timer = setInterval(() => (now.value = Date.now()), 1000)
onBeforeUnmount(() => clearInterval(timer))
const remaining = computed(() => (props.expiresAt ? Math.max(0, Math.round((Date.parse(props.expiresAt) - now.value) / 1000)) : 0))
const active = computed(() => remaining.value > 0)

const names = ref<Record<string, string>>({})
const rooms = ref<Record<string, string>>({})
watch(
  () => props.candidates,
  (list) => {
    for (const c of list) names.value[c.id] ??= `${c.manufacturer} ${c.model}`.slice(0, 80)
  },
  { immediate: true },
)
// RSSI dBm -> 0..4 bars
const bars = (rssi: number) => (rssi >= -55 ? 4 : rssi >= -65 ? 3 : rssi >= -75 ? 2 : rssi >= -85 ? 1 : 0)
</script>

<template>
  <section class="pairing">
    <header class="pairing__head">
      <strong>{{ gatewayName }}</strong>
      <span v-if="active" class="pairing__timer" data-testid="pairing-remaining">{{ t.remaining.replace('{s}', String(remaining)) }}</span>
      <v-btn v-if="active" size="small" variant="text" :disabled="disabled" @click="emit('stop')">{{ t.stop }}</v-btn>
      <v-btn v-else size="small" color="primary" variant="tonal" :disabled="disabled" data-testid="pairing-start" @click="emit('start')">
        {{ t.start }}
      </v-btn>
    </header>
    <p class="pairing__hint">{{ active ? t.waiting : t.inactive }}</p>
    <ul v-if="active && candidates.length" class="pairing__list" role="list">
      <li v-for="c in candidates" :key="c.id" class="pairing__row" :data-testid="`candidate-${c.id}`">
        <div class="pairing__info">
          <strong>{{ c.manufacturer }} {{ c.model }}</strong>
          <span class="pairing__meta">{{ kindLabels[c.kind] ?? c.kind }} · {{ c.protocol }} · {{ c.address }}</span>
          <span class="pairing__signal" :title="`${c.rssi} dBm`" :aria-label="`${t.signal} ${c.rssi} dBm`">
            <span v-for="b in 4" :key="b" :class="{ 'pairing__bar--on': b <= bars(c.rssi) }" :style="{ height: `${3 + b * 3}px` }" />
          </span>
        </div>
        <input v-model="names[c.id]" :aria-label="t.name" :placeholder="t.name" maxlength="80" class="pairing__input" />
        <input v-model="rooms[c.id]" :aria-label="t.room" :placeholder="t.room" maxlength="80" class="pairing__input" />
        <v-btn
          size="small"
          variant="tonal"
          :disabled="disabled || !(names[c.id] ?? '').trim()"
          :data-testid="`candidate-accept-${c.id}`"
          @click="emit('accept', c.id, (names[c.id] ?? '').trim(), (rooms[c.id] ?? '').trim())"
        >
          {{ t.accept }}
        </v-btn>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.pairing {
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.pairing__head {
  display: flex;
  align-items: center;
  gap: 8px;
}
.pairing__timer {
  margin-left: auto;
  font-size: 0.8125rem;
  font-variant-numeric: tabular-nums;
}
.pairing__head .v-btn:last-child {
  margin-left: auto;
}
.pairing__timer + .v-btn {
  margin-left: 0 !important;
}
.pairing__hint {
  margin: 4px 0 0;
  font-size: 0.8125rem;
  opacity: 0.65;
}
.pairing__list {
  margin: 8px 0 0;
  padding: 0;
  list-style: none;
}
.pairing__row {
  display: grid;
  grid-template-columns: minmax(180px, 1.5fr) 1fr 1fr auto;
  align-items: center;
  gap: 8px;
  padding: 6px 0;
  border-bottom: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
.pairing__info {
  display: flex;
  flex-direction: column;
  font-size: 0.8125rem;
}
.pairing__meta {
  font-size: 0.75rem;
  opacity: 0.6;
}
.pairing__signal {
  display: inline-flex;
  align-items: flex-end;
  gap: 2px;
  height: 16px;
}
.pairing__signal span {
  width: 4px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.15);
}
.pairing__signal .pairing__bar--on {
  background: rgb(var(--v-theme-success, 76, 175, 80));
}
.pairing__input {
  min-width: 0;
  padding: 4px 8px;
  font: inherit;
  font-size: 0.8125rem;
  color: inherit;
  background: transparent;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), 0.3);
  border-radius: 4px;
}
</style>
