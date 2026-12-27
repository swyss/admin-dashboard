<script setup lang="ts">
import { computed, watch } from 'vue'
import type { PlannerEvent, PlannerTodo, PlannerView } from '../types'
import { addDays, startOfDay, startOfWeek } from '../utils/calendar-grid'
import { PLANNER_LABELS_EN, planRange, type PlannerLabels } from '../utils/planner'
import PlannerAgenda from './PlannerAgenda.vue'
import PlannerMonth from './PlannerMonth.vue'
import PlannerTimeGrid from './PlannerTimeGrid.vue'

/**
 * Calendar with appointments and todos: month, week, day and agenda view.
 * The parent loads data for the range emitted by `rangeChange`.
 */
const props = withDefaults(
  defineProps<{
    events: PlannerEvent[]
    todos?: PlannerTodo[]
    views?: PlannerView[]
    locale?: string
    weekStart?: 0 | 1
    dayStartHour?: number
    dayEndHour?: number
    agendaDays?: number
    maxItemsPerDay?: number
    showTodos?: boolean
    readonly?: boolean
    loading?: boolean
    height?: number
    now?: Date
    labels?: Partial<PlannerLabels>
  }>(),
  {
    todos: () => [],
    views: () => ['month', 'week', 'day', 'agenda'],
    locale: undefined,
    weekStart: 1,
    dayStartHour: 7,
    dayEndHour: 22,
    agendaDays: 14,
    maxItemsPerDay: 3,
    showTodos: true,
    readonly: false,
    loading: false,
    height: 600,
    now: undefined,
    labels: () => ({}),
  },
)

const emit = defineEmits<{
  eventClick: [event: PlannerEvent]
  todoToggle: [todo: PlannerTodo, done: boolean]
  dateClick: [date: Date]
  /** Empty slot clicked: create an appointment there */
  create: [start: Date, allDay: boolean]
  rangeChange: [range: { start: Date; end: Date; view: PlannerView }]
}>()

const focus = defineModel<Date>({ default: () => new Date() })
const view = defineModel<PlannerView>('view', { default: 'month' })

const t = computed(() => ({ ...PLANNER_LABELS_EN, ...props.labels }))
const range = computed(() => planRange(focus.value, view.value, props.weekStart, props.agendaDays))
watch(range, (r) => emit('rangeChange', { ...r, view: view.value }), { immediate: true })

const fmt = (o: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat(props.locale, o)
const title = computed(() => {
  const f = focus.value
  if (view.value === 'month') return fmt({ month: 'long', year: 'numeric' }).format(f)
  if (view.value === 'day') return fmt({ weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }).format(f)
  const short = fmt({ day: 'numeric', month: 'short' })
  const start = view.value === 'week' ? startOfWeek(f, props.weekStart) : startOfDay(f)
  const end = addDays(start, (view.value === 'week' ? 7 : props.agendaDays) - 1)
  return `${short.format(start)} – ${short.format(end)} ${end.getFullYear()}`
})

function shift(direction: -1 | 1): void {
  const f = focus.value
  if (view.value === 'month') focus.value = new Date(f.getFullYear(), f.getMonth() + direction, 1)
  else focus.value = addDays(f, direction * (view.value === 'week' ? 7 : view.value === 'day' ? 1 : props.agendaDays))
}

function openDay(day: Date): void {
  focus.value = day
  if (props.views.includes('day')) view.value = 'day'
  emit('dateClick', day)
}

const shared = computed(() => ({
  events: props.events,
  todos: props.todos,
  locale: props.locale,
  showTodos: props.showTodos,
  readonly: props.readonly,
  height: props.height,
  now: props.now,
  labels: t.value,
}))
</script>

<template>
  <div class="planner">
    <div class="planner__toolbar">
      <v-btn variant="outlined" size="small" data-testid="planner-today" @click="focus = new Date(now ?? Date.now())">{{ t.today }}</v-btn>
      <v-btn icon="mdi-chevron-left" variant="text" size="small" :aria-label="t.previous" data-testid="planner-prev" @click="shift(-1)" />
      <v-btn icon="mdi-chevron-right" variant="text" size="small" :aria-label="t.next" data-testid="planner-next" @click="shift(1)" />
      <h3 class="planner__title" aria-live="polite" data-testid="planner-title">{{ title }}</h3>
      <v-progress-circular v-if="loading" indeterminate size="18" width="2" color="primary" />
      <v-spacer />
      <slot name="actions" />
      <v-btn-toggle v-if="views.length > 1" v-model="view" mandatory density="compact" variant="outlined" divided color="primary">
        <v-btn v-for="v in views" :key="v" :value="v" size="small" :data-testid="`planner-view-${v}`">{{ t[v] }}</v-btn>
      </v-btn-toggle>
    </div>

    <PlannerMonth
      v-if="view === 'month'"
      v-bind="shared"
      :focus="focus"
      :week-start="weekStart"
      :max-items-per-day="maxItemsPerDay"
      @event-click="emit('eventClick', $event)"
      @todo-toggle="(td, done) => emit('todoToggle', td, done)"
      @date-click="openDay"
      @slot-click="(s, a) => emit('create', s, a)"
    />
    <PlannerTimeGrid
      v-else-if="view === 'week' || view === 'day'"
      v-bind="shared"
      :start="range.start"
      :days="view === 'day' ? 1 : 7"
      :day-start-hour="dayStartHour"
      :day-end-hour="dayEndHour"
      @event-click="emit('eventClick', $event)"
      @todo-toggle="(td, done) => emit('todoToggle', td, done)"
      @date-click="openDay"
      @slot-click="(s, a) => emit('create', s, a)"
    />
    <PlannerAgenda
      v-else
      v-bind="shared"
      :start="range.start"
      :days="agendaDays"
      @event-click="emit('eventClick', $event)"
      @todo-toggle="(td, done) => emit('todoToggle', td, done)"
      @date-click="openDay"
    />
  </div>
</template>

<style scoped>
.planner {
  display: flex;
  flex-direction: column;
  gap: 8px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  min-width: 0;
}
.planner__toolbar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px;
}
.planner__title {
  font-size: 1.1rem;
  font-weight: 500;
  margin: 0 8px;
  text-transform: capitalize;
}
</style>
