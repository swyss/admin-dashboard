<script setup lang="ts">
import { computed } from 'vue'
import type { CountdownItem, ImportantDateKind } from '../types'
import { formatTime } from '../utils/format'

const props = withDefaults(
  defineProps<{
    items: readonly CountdownItem[]
    /** Show only the next n entries (0: all) */
    limit?: number
    removable?: boolean
    locale?: string
    labels?: Partial<Record<ImportantDateKind, string> & { today: string; tomorrow: string; inDays: string; ago: string; empty: string; remove: string; years: string }>
  }>(),
  { limit: 0, removable: false, locale: undefined, labels: () => ({}) },
)
const emit = defineEmits<{ remove: [id: number | string] }>()

const t = computed(() => ({
  anniversary: 'Anniversary',
  birthday: 'Birthday',
  trip: 'Trip',
  event: 'Event',
  other: 'Date',
  today: 'Today',
  tomorrow: 'Tomorrow',
  inDays: 'in {n} days',
  ago: '{n} days ago',
  empty: 'No dates',
  remove: 'Remove',
  years: '{n}.',
  ...props.labels,
}))
const ICONS: Record<ImportantDateKind, string> = {
  anniversary: 'mdi-heart-outline',
  birthday: 'mdi-cake-variant-outline',
  trip: 'mdi-airplane',
  event: 'mdi-calendar-star',
  other: 'mdi-calendar',
}
const rows = computed(() => (props.limit > 0 ? props.items.slice(0, props.limit) : props.items))
function relative(days: number): string {
  if (days === 0) return t.value.today
  if (days === 1) return t.value.tomorrow
  return (days > 0 ? t.value.inDays : t.value.ago).replace('{n}', String(Math.abs(days)))
}
</script>

<template>
  <p v-if="!rows.length" class="countdown__empty">{{ t.empty }}</p>
  <ul v-else class="countdown" role="list">
    <li v-for="d in rows" :key="d.id" class="countdown__row" :class="{ 'countdown__row--soon': d.daysUntil >= 0 && d.daysUntil <= 7 }">
      <span class="mdi countdown__icon" :class="ICONS[d.kind]" aria-hidden="true" />
      <div class="countdown__body">
        <strong>{{ d.title }}</strong>
        <span class="countdown__meta">
          {{ t[d.kind] }}<template v-if="d.years"> · {{ t.years.replace('{n}', String(d.years)) }}</template> ·
          {{ formatTime(d.nextDate, 'day', locale) }}
        </span>
      </div>
      <span class="countdown__days" :data-testid="`countdown-${d.id}`">{{ relative(d.daysUntil) }}</span>
      <button v-if="removable" type="button" class="countdown__remove mdi mdi-close" :aria-label="`${t.remove} ${d.title}`" @click="emit('remove', d.id)" />
    </li>
  </ul>
</template>

<style scoped>
.countdown {
  margin: 0;
  padding: 0;
  list-style: none;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.countdown__empty {
  margin: 0;
  opacity: 0.65;
}
.countdown__row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 0;
  border-bottom: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
.countdown__row:last-child {
  border-bottom: 0;
}
.countdown__icon {
  font-size: 20px;
  opacity: 0.65;
}
.countdown__body {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
  font-size: 0.875rem;
}
.countdown__meta {
  font-size: 0.75rem;
  opacity: 0.6;
}
.countdown__days {
  font-size: 0.8125rem;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
.countdown__row--soon .countdown__days {
  font-weight: 600;
  color: rgb(var(--v-theme-primary, 25, 118, 210));
}
.countdown__remove {
  padding: 2px;
  font-size: 16px;
  color: inherit;
  background: none;
  border: 0;
  cursor: pointer;
  opacity: 0.5;
}
</style>
