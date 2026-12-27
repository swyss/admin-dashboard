<script setup lang="ts">
import { computed } from 'vue'
import type { PlannerEvent, PlannerTodo } from '../types'
import { addDays, dayKey, eventsOnDay, sameDay, startOfDay } from '../utils/calendar-grid'
import { resolveColor } from '../utils/color'
import { PLANNER_LABELS_EN, placePlanner, todosOnDay, type PlacedPlannerEvent, type PlannerLabels } from '../utils/planner'

/** Chronological list of days with appointments and todos. */
const props = withDefaults(
  defineProps<{
    events: PlannerEvent[]
    todos?: PlannerTodo[]
    start: Date
    days?: number
    locale?: string
    showTodos?: boolean
    readonly?: boolean
    /** Max height; 0 = grow with content */
    height?: number
    now?: Date
    labels?: Partial<PlannerLabels>
  }>(),
  {
    todos: () => [],
    days: 14,
    locale: undefined,
    showTodos: true,
    readonly: false,
    height: 560,
    now: undefined,
    labels: () => ({}),
  },
)

const emit = defineEmits<{
  eventClick: [event: PlannerEvent]
  todoToggle: [todo: PlannerTodo, done: boolean]
  dateClick: [date: Date]
}>()

const t = computed(() => ({ ...PLANNER_LABELS_EN, ...props.labels }))
const placed = computed(() => placePlanner(props.events))
const fmt = (o: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat(props.locale, o)
const dayFmt = computed(() => fmt({ weekday: 'long', day: 'numeric', month: 'long' }))
const timeFmt = computed(() => fmt({ hour: '2-digit', minute: '2-digit' }))
const shortFmt = computed(() => fmt({ day: 'numeric', month: 'short' }))

const groups = computed(() =>
  Array.from({ length: props.days }, (_, i) => addDays(startOfDay(props.start), i))
    .map((day) => ({
      day,
      key: dayKey(day),
      isToday: sameDay(day, props.now ?? new Date()),
      events: eventsOnDay(placed.value, day),
      todos: props.showTodos ? todosOnDay(props.todos, day) : [],
    }))
    .filter((g) => g.events.length + g.todos.length > 0),
)

function when(e: PlacedPlannerEvent, day: Date): string {
  if (e.allDay) {
    const last = addDays(e.endDate, -1)
    return sameDay(e.startDate, last) ? t.value.allDay : `${shortFmt.value.format(e.startDate)} – ${shortFmt.value.format(last)}`
  }
  const startsToday = sameDay(e.startDate, day)
  const endsToday = sameDay(e.endDate, day) || e.endDate.getTime() === addDays(day, 1).getTime()
  return `${startsToday ? timeFmt.value.format(e.startDate) : '…'} – ${endsToday ? timeFmt.value.format(e.endDate) : '…'}`
}
</script>

<template>
  <div class="pa" :style="height ? { maxHeight: `${height}px` } : undefined">
    <section v-for="g in groups" :key="g.key" class="pa__day" :data-date="g.key">
      <h4>
        <button type="button" :class="{ 'pa__today': g.isToday }" @click="emit('dateClick', g.day)">{{ dayFmt.format(g.day) }}</button>
      </h4>
      <button
        v-for="e in g.events"
        :key="e.id"
        type="button"
        class="pa__item"
        :style="{ '--ev': resolveColor(e.color || 'primary') }"
        data-testid="planner-event"
        @click="emit('eventClick', e)"
      >
        <span class="pa__time">{{ when(e, g.day) }}</span>
        <span class="pa__title">
          <v-icon v-if="e.recurring" icon="mdi-repeat" size="14" :aria-label="t.recurring" />
          <v-icon v-if="e.readonly" icon="mdi-lock-outline" size="14" :aria-label="t.readonly" />
          {{ e.title }}
        </span>
        <span v-if="e.location" class="pa__loc"><v-icon icon="mdi-map-marker-outline" size="14" />{{ e.location }}</span>
      </button>
      <label v-for="td in g.todos" :key="td.id" class="pa__todo" :class="{ 'pa__todo--done': td.done }">
        <input
          type="checkbox"
          :checked="td.done"
          :disabled="readonly"
          data-testid="planner-todo"
          @change="emit('todoToggle', td, ($event.target as HTMLInputElement).checked)"
        />
        <span class="pa__title">{{ td.text }}</span>
        <span v-if="td.listTitle" class="pa__loc">{{ td.listTitle }}</span>
      </label>
    </section>
    <p v-if="groups.length === 0" class="pa__empty">{{ t.empty }}</p>
  </div>
</template>

<style scoped>
.pa {
  overflow-y: auto;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.pa__day h4 {
  margin: 12px 0 4px;
}
.pa__day h4 button {
  all: unset;
  font-size: 0.85rem;
  font-weight: 600;
  text-transform: capitalize;
  cursor: pointer;
}
.pa__day h4 button:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
}
.pa__today {
  color: rgb(var(--v-theme-primary, 25, 118, 210));
}
.pa__item,
.pa__todo {
  all: unset;
  box-sizing: border-box;
  display: grid;
  grid-template-columns: 130px minmax(0, 1fr) auto;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 6px 8px;
  margin-bottom: 4px;
  border-radius: 6px;
  font-size: 0.85rem;
}
.pa__item {
  border-left: 4px solid var(--ev);
  background: color-mix(in srgb, var(--ev) 8%, transparent);
  cursor: pointer;
}
.pa__item:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
}
.pa__todo {
  border-left: 4px dashed rgb(var(--v-theme-warning, 251, 140, 0));
}
.pa__todo input {
  justify-self: start;
  margin: 0 0 0 2px;
  accent-color: rgb(var(--v-theme-warning, 251, 140, 0));
}
.pa__todo--done .pa__title {
  text-decoration: line-through;
  opacity: 0.55;
}
.pa__time {
  opacity: 0.7;
  font-variant-numeric: tabular-nums;
}
.pa__title {
  overflow: hidden;
  text-overflow: ellipsis;
}
.pa__loc {
  opacity: 0.65;
  font-size: 0.8rem;
  display: inline-flex;
  gap: 2px;
  align-items: center;
}
.pa__empty {
  opacity: 0.6;
  padding: 24px;
  text-align: center;
}
@media (max-width: 600px) {
  .pa__item,
  .pa__todo {
    grid-template-columns: 1fr;
    gap: 2px;
  }
}
</style>
