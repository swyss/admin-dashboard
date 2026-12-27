<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { addDays, dayKey, monthGrid, sameDay, startOfDay, startOfWeek } from '../utils/calendar-grid'

/** Compact month picker with markers for days with appointments or todos. */
const props = withDefaults(
  defineProps<{
    /** Days (YYYY-MM-DD) with appointments */
    eventDays?: string[]
    /** Days (YYYY-MM-DD) with open todos */
    todoDays?: string[]
    locale?: string
    weekStart?: 0 | 1
    now?: Date
    labels?: Partial<{ previous: string; next: string; today: string }>
  }>(),
  { eventDays: () => [], todoDays: () => [], locale: undefined, weekStart: 1, now: undefined, labels: () => ({}) },
)
const emit = defineEmits<{ monthChange: [month: Date] }>()
const selected = defineModel<Date>({ default: () => new Date() })

const t = computed(() => ({ previous: 'Previous month', next: 'Next month', today: 'Today', ...props.labels }))
const month = ref(new Date(selected.value.getFullYear(), selected.value.getMonth(), 1))
watch(selected, (d) => {
  if (d.getFullYear() !== month.value.getFullYear() || d.getMonth() !== month.value.getMonth()) month.value = new Date(d.getFullYear(), d.getMonth(), 1)
})
watch(month, (m) => emit('monthChange', m))

const events = computed(() => new Set(props.eventDays))
const todos = computed(() => new Set(props.todoDays))
const today = computed(() => startOfDay(props.now ?? new Date()))
const fmt = (o: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat(props.locale, o)
const title = computed(() => fmt({ month: 'long', year: 'numeric' }).format(month.value))
const longFmt = computed(() => fmt({ dateStyle: 'full' }))
const weekdays = computed(() => {
  const f = fmt({ weekday: 'narrow' })
  return Array.from({ length: 7 }, (_, i) => f.format(addDays(startOfWeek(new Date(2024, 0, 10), props.weekStart), i)))
})
const days = computed(() =>
  monthGrid(month.value, props.weekStart)
    .flat()
    .map((day) => {
      const key = dayKey(day)
      return {
        day,
        key,
        outside: day.getMonth() !== month.value.getMonth(),
        isToday: sameDay(day, today.value),
        isSelected: sameDay(day, selected.value),
        hasEvents: events.value.has(key),
        hasTodos: todos.value.has(key),
      }
    }),
)

const step = (n: number) => (month.value = new Date(month.value.getFullYear(), month.value.getMonth() + n, 1))

function onKey(event: KeyboardEvent, day: Date): void {
  const moves: Record<string, number> = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 }
  const delta = moves[event.key]
  if (delta === undefined) return
  event.preventDefault()
  selected.value = addDays(day, delta)
  requestAnimationFrame(() => (event.currentTarget as HTMLElement | null)?.parentElement?.querySelector<HTMLElement>('[aria-selected="true"]')?.focus())
}
</script>

<template>
  <div class="mini">
    <div class="mini__head">
      <v-btn icon="mdi-chevron-left" size="x-small" variant="text" :aria-label="t.previous" @click="step(-1)" />
      <button type="button" class="mini__title" :title="t.today" @click="selected = new Date(today)">{{ title }}</button>
      <v-btn icon="mdi-chevron-right" size="x-small" variant="text" :aria-label="t.next" @click="step(1)" />
    </div>
    <div class="mini__grid" role="grid" :aria-label="title">
      <span v-for="(w, i) in weekdays" :key="i" class="mini__wd" role="columnheader">{{ w }}</span>
      <button
        v-for="d in days"
        :key="d.key"
        type="button"
        role="gridcell"
        class="mini__day"
        :class="{ 'mini__day--outside': d.outside, 'mini__day--today': d.isToday, 'mini__day--selected': d.isSelected }"
        :aria-selected="d.isSelected"
        :aria-label="longFmt.format(d.day)"
        :tabindex="d.isSelected ? 0 : -1"
        :data-date="d.key"
        @click="selected = d.day"
        @keydown="onKey($event, d.day)"
      >
        {{ d.day.getDate() }}
        <span class="mini__marks">
          <i v-if="d.hasEvents" class="mini__mark" />
          <i v-if="d.hasTodos" class="mini__mark mini__mark--todo" />
        </span>
      </button>
    </div>
  </div>
</template>

<style scoped>
.mini {
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  width: 100%;
  max-width: 300px;
}
.mini__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.mini__title {
  all: unset;
  font-size: 0.9rem;
  font-weight: 500;
  text-transform: capitalize;
  cursor: pointer;
}
.mini__title:focus-visible,
.mini__day:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
}
.mini__grid {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 2px;
}
.mini__wd {
  font-size: 0.68rem;
  opacity: 0.55;
  text-align: center;
  padding: 2px 0;
}
.mini__day {
  all: unset;
  position: relative;
  aspect-ratio: 1;
  display: grid;
  place-items: center;
  font-size: 0.78rem;
  border-radius: 50%;
  cursor: pointer;
  font-variant-numeric: tabular-nums;
}
.mini__day:hover {
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.06);
}
.mini__day--outside {
  opacity: 0.4;
}
.mini__day--today {
  color: rgb(var(--v-theme-primary, 25, 118, 210));
  font-weight: 700;
}
.mini__day--selected {
  background: rgb(var(--v-theme-primary, 25, 118, 210)) !important;
  color: rgb(var(--v-theme-on-primary, 255, 255, 255));
}
.mini__marks {
  position: absolute;
  bottom: 2px;
  left: 0;
  right: 0;
  display: flex;
  justify-content: center;
  gap: 2px;
}
.mini__mark {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: rgb(var(--v-theme-primary, 25, 118, 210));
}
.mini__mark--todo {
  background: rgb(var(--v-theme-warning, 251, 140, 0));
}
.mini__day--selected .mini__mark {
  background: currentColor;
}
</style>
