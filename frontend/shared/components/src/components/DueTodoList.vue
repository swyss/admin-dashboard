<script setup lang="ts">
import { computed } from 'vue'
import type { PlannerTodo } from '../types'
import { startOfDay } from '../utils/calendar-grid'
import { groupTodos, parseMoment } from '../utils/planner'

/** Open todos grouped into overdue, today and upcoming, with checkboxes. */
const props = withDefaults(
  defineProps<{
    todos: PlannerTodo[]
    locale?: string
    readonly?: boolean
    /** IDs being saved */
    pending?: string[]
    /** Upcoming items shown at most */
    maxUpcoming?: number
    showDone?: boolean
    now?: Date
    labels?: Partial<{ overdue: string; today: string; upcoming: string; done: string; empty: string; more: string }>
  }>(),
  { locale: undefined, readonly: false, pending: () => [], maxUpcoming: 8, showDone: false, now: undefined, labels: () => ({}) },
)
const emit = defineEmits<{ toggle: [todo: PlannerTodo, done: boolean]; select: [todo: PlannerTodo] }>()

const t = computed(() => ({
  overdue: 'Overdue',
  today: 'Today',
  upcoming: 'Upcoming',
  done: 'Done',
  empty: 'No open tasks with a due date',
  more: '+{n} more',
  ...props.labels,
}))
const today = computed(() => startOfDay(props.now ?? new Date()))
const groups = computed(() => groupTodos(props.todos, today.value))
const pending = computed(() => new Set(props.pending))
const dayFmt = computed(() => new Intl.DateTimeFormat(props.locale, { weekday: 'short', day: 'numeric', month: 'short' }))
const rel = computed(() => new Intl.RelativeTimeFormat(props.locale, { numeric: 'auto' }))

function dueLabel(todo: PlannerTodo): string {
  const days = Math.round((parseMoment(todo.due).getTime() - today.value.getTime()) / 86_400_000)
  return Math.abs(days) <= 6 ? rel.value.format(days, 'day') : dayFmt.value.format(parseMoment(todo.due))
}

const sections = computed(() => {
  const up = groups.value.upcoming
  const list = [
    { key: 'overdue', title: t.value.overdue, items: groups.value.overdue, hidden: 0 },
    { key: 'today', title: t.value.today, items: groups.value.today, hidden: 0 },
    { key: 'upcoming', title: t.value.upcoming, items: up.slice(0, props.maxUpcoming), hidden: Math.max(0, up.length - props.maxUpcoming) },
  ]
  if (props.showDone) list.push({ key: 'done', title: t.value.done, items: groups.value.done, hidden: 0 })
  return list.filter((s) => s.items.length > 0)
})
</script>

<template>
  <div class="dtl">
    <section v-for="s in sections" :key="s.key" class="dtl__section" :class="`dtl__section--${s.key}`" :data-testid="`due-${s.key}`">
      <h4 class="dtl__heading">{{ s.title }} <span class="dtl__count">{{ s.items.length + s.hidden }}</span></h4>
      <div v-for="td in s.items" :key="td.id" class="dtl__item" :class="{ 'dtl__item--done': td.done }">
        <v-checkbox-btn
          :model-value="td.done"
          :disabled="readonly || pending.has(td.id)"
          density="compact"
          color="warning"
          :aria-label="td.text"
          data-testid="due-toggle"
          @update:model-value="emit('toggle', td, !!$event)"
        />
        <button type="button" class="dtl__text" @click="emit('select', td)">
          <span class="dtl__main">
            <v-icon v-if="td.priority === 'high'" icon="mdi-arrow-up-bold" size="14" color="error" />
            {{ td.text }}
          </span>
          <span class="dtl__meta">
            <span :class="{ 'dtl__due--late': s.key === 'overdue' }">{{ dueLabel(td) }}</span>
            <span v-if="td.listTitle"> · {{ td.listTitle }}</span>
          </span>
        </button>
        <v-progress-circular v-if="pending.has(td.id)" indeterminate size="14" width="2" />
      </div>
      <p v-if="s.hidden" class="dtl__more">{{ t.more.replace('{n}', String(s.hidden)) }}</p>
    </section>
    <p v-if="sections.length === 0" class="dtl__empty">{{ t.empty }}</p>
  </div>
</template>

<style scoped>
.dtl {
  display: flex;
  flex-direction: column;
  gap: 8px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.dtl__heading {
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  opacity: 0.7;
  margin: 0 0 2px;
  display: flex;
  gap: 6px;
  align-items: center;
}
.dtl__section--overdue .dtl__heading {
  color: rgb(var(--v-theme-error, 176, 0, 32));
  opacity: 1;
}
.dtl__count {
  font-size: 0.7rem;
  padding: 0 6px;
  border-radius: 8px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.08);
}
.dtl__item {
  display: flex;
  align-items: center;
  gap: 2px;
  min-width: 0;
}
.dtl__text {
  all: unset;
  display: flex;
  flex-direction: column;
  min-width: 0;
  flex: 1;
  cursor: pointer;
}
.dtl__text:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
}
.dtl__main {
  font-size: 0.875rem;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.dtl__meta {
  font-size: 0.72rem;
  opacity: 0.65;
}
.dtl__due--late {
  color: rgb(var(--v-theme-error, 176, 0, 32));
}
.dtl__item--done .dtl__main {
  text-decoration: line-through;
  opacity: 0.55;
}
.dtl__more,
.dtl__empty {
  font-size: 0.8rem;
  opacity: 0.6;
  margin: 0;
}
</style>
