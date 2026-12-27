<script setup lang="ts">
import { computed } from 'vue'
import type { WastePickup } from '../types'
import { resolveColor } from '../utils/color'

const props = withDefaults(
  defineProps<{
    pickups: WastePickup[]
    /** Days ahead to show */
    days?: number
    /** Reference date YYYY-MM-DD (default: today, local time) */
    today?: string | null
    locale?: string
    labels?: Partial<{ today: string; tomorrow: string; inDays: string; empty: string; prepare: string }>
  }>(),
  { days: 14, today: null, locale: undefined, labels: () => ({}) },
)

const t = computed(() => ({
  today: 'Today',
  tomorrow: 'Tomorrow',
  inDays: 'in {n} days',
  empty: 'No pickups planned',
  prepare: 'put out this evening',
  ...props.labels,
}))

const DAY = 86_400_000
const localKey = (d: Date) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
/** Whole days between two YYYY-MM-DD dates (UTC arithmetic avoids DST issues). */
const diffDays = (from: string, to: string) => Math.round((Date.parse(`${to}T00:00:00Z`) - Date.parse(`${from}T00:00:00Z`)) / DAY)

const todayKey = computed(() => props.today ?? localKey(new Date()))
const dateFmt = computed(() => new Intl.DateTimeFormat(props.locale, { weekday: 'short', day: 'numeric', month: 'short', timeZone: 'UTC' }))

const upcoming = computed(() =>
  props.pickups
    .map((p) => ({ ...p, inDays: diffDays(todayKey.value, p.date) }))
    .filter((p) => p.inDays >= 0 && p.inDays <= props.days)
    .sort((a, b) => a.inDays - b.inDays || a.type.localeCompare(b.type)),
)

function when(n: number): string {
  if (n === 0) return t.value.today
  if (n === 1) return t.value.tomorrow
  return t.value.inDays.replace('{n}', String(n))
}
</script>

<template>
  <ul class="waste" data-testid="waste-list">
    <li v-for="p in upcoming" :key="`${p.date}-${p.type}`" class="waste__row" :class="{ 'waste__row--soon': p.inDays <= 1 }">
      <span class="waste__swatch" :style="{ background: resolveColor(p.color ?? 'primary') }" />
      <span class="waste__type">{{ p.type }}</span>
      <span class="waste__date">{{ dateFmt.format(Date.parse(`${p.date}T00:00:00Z`)) }}</span>
      <span class="waste__when">
        {{ when(p.inDays) }}<small v-if="p.inDays === 1" class="waste__prepare"> · {{ t.prepare }}</small>
      </span>
    </li>
    <li v-if="upcoming.length === 0" class="waste__empty">{{ t.empty }}</li>
  </ul>
</template>

<style scoped>
.waste {
  list-style: none;
  margin: 0;
  padding: 0;
  min-width: 260px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-size: 0.875rem;
}
.waste__row {
  display: grid;
  grid-template-columns: 4px 1fr auto;
  grid-template-rows: auto auto;
  column-gap: 10px;
  padding: 6px 0;
  border-bottom: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
.waste__swatch {
  grid-row: span 2;
  border-radius: 2px;
}
.waste__type {
  font-weight: 500;
}
.waste__date {
  text-align: right;
  opacity: 0.65;
  font-variant-numeric: tabular-nums;
}
.waste__when {
  grid-column: 2 / span 2;
  font-size: 0.8125rem;
  opacity: 0.7;
}
.waste__row--soon .waste__when {
  opacity: 1;
  color: rgb(var(--v-theme-warning, 251, 140, 0));
  font-weight: 500;
}
.waste__prepare {
  font-weight: 400;
}
.waste__empty {
  padding: 8px 0;
  opacity: 0.6;
}
</style>
