<script setup lang="ts">
import { computed } from 'vue'
import type { PlannerEvent, PlannerTodo } from '../types'
import { addDays, dayKey, eventsOnDay, monthGrid, sameDay, startOfDay, startOfWeek } from '../utils/calendar-grid'
import { resolveColor } from '../utils/color'
import { PLANNER_LABELS_EN, placePlanner, todosOnDay, type PlacedPlannerEvent, type PlannerLabels } from '../utils/planner'

/** Month grid with appointments and due todos per day. */
const props = withDefaults(
  defineProps<{
    events: PlannerEvent[]
    todos?: PlannerTodo[]
    focus: Date
    locale?: string
    weekStart?: 0 | 1
    /** Appointments + todos shown per day before "+N" */
    maxItemsPerDay?: number
    showTodos?: boolean
    readonly?: boolean
    height?: number
    now?: Date
    labels?: Partial<PlannerLabels>
  }>(),
  {
    todos: () => [],
    locale: undefined,
    weekStart: 1,
    maxItemsPerDay: 3,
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
  slotClick: [start: Date, allDay: boolean]
}>()

const t = computed(() => ({ ...PLANNER_LABELS_EN, ...props.labels }))
const today = computed(() => startOfDay(props.now ?? new Date()))
const placed = computed(() => placePlanner(props.events))
const fmt = (o: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat(props.locale, o)
const weekdayFmt = computed(() => fmt({ weekday: 'short' }))
const timeFmt = computed(() => fmt({ hour: '2-digit', minute: '2-digit' }))
const longFmt = computed(() => fmt({ weekday: 'long', day: 'numeric', month: 'long' }))
const weekdays = computed(() =>
  Array.from({ length: 7 }, (_, i) => weekdayFmt.value.format(addDays(startOfWeek(new Date(2024, 0, 10), props.weekStart), i))),
)

const cells = computed(() =>
  monthGrid(props.focus, props.weekStart)
    .flat()
    .map((day) => {
      const events = eventsOnDay(placed.value, day)
      const todos = props.showTodos ? todosOnDay(props.todos, day) : []
      const eventSlots = Math.min(events.length, props.maxItemsPerDay)
      const todoSlots = Math.min(todos.length, Math.max(0, props.maxItemsPerDay - eventSlots))
      return {
        day,
        key: dayKey(day),
        events: events.slice(0, eventSlots),
        todos: todos.slice(0, todoSlots),
        hidden: events.length - eventSlots + todos.length - todoSlots,
        outside: day.getMonth() !== props.focus.getMonth(),
        isToday: sameDay(day, today.value),
      }
    }),
)

const colorOf = (e: PlannerEvent) => resolveColor(e.color || 'primary')
const describe = (e: PlacedPlannerEvent) =>
  `${e.title}, ${e.allDay ? t.value.allDay : `${timeFmt.value.format(e.startDate)}–${timeFmt.value.format(e.endDate)}`}${e.location ? `, ${e.location}` : ''}`
// Continuation of a multi-day event started before this day
const continues = (e: PlacedPlannerEvent, day: Date) => e.startDate.getTime() < day.getTime()

function onCell(day: Date): void {
  if (!props.readonly) emit('slotClick', day, true)
}
</script>

<template>
  <div class="pm" :style="{ '--pm-height': `${height}px` }" role="grid">
    <div v-for="w in weekdays" :key="w" class="pm__weekday" role="columnheader">{{ w }}</div>
    <div
      v-for="cell in cells"
      :key="cell.key"
      role="gridcell"
      class="pm__cell"
      :class="{ 'pm__cell--outside': cell.outside, 'pm__cell--today': cell.isToday, 'pm__cell--editable': !readonly }"
      :data-date="cell.key"
      @click="onCell(cell.day)"
    >
      <div class="pm__head">
        <button type="button" class="pm__daynum" :aria-label="longFmt.format(cell.day)" @click.stop="emit('dateClick', cell.day)">
          {{ cell.day.getDate() }}
        </button>
        <button v-if="cell.hidden" type="button" class="pm__more" @click.stop="emit('dateClick', cell.day)">
          {{ t.more.replace('{n}', String(cell.hidden)) }}
        </button>
      </div>
      <button
        v-for="e in cell.events"
        :key="e.id"
        type="button"
        class="pm__chip"
        :class="{ 'pm__chip--allday': e.allDay, 'pm__chip--cont': e.allDay && continues(e, cell.day) }"
        :style="{ '--ev': colorOf(e) }"
        :title="describe(e)"
        data-testid="planner-event"
        @click.stop="emit('eventClick', e)"
      >
        <span v-if="!e.allDay" class="pm__time">{{ timeFmt.format(e.startDate) }}</span>
        <v-icon v-if="e.recurring" icon="mdi-repeat" size="10" class="pm__icon" />{{ e.title }}
      </button>
      <label v-for="td in cell.todos" :key="td.id" class="pm__todo" :class="{ 'pm__todo--done': td.done }" :title="td.listTitle ?? undefined" @click.stop>
        <input
          type="checkbox"
          :checked="td.done"
          :disabled="readonly"
          :aria-label="td.text"
          data-testid="planner-todo"
          @change="emit('todoToggle', td, ($event.target as HTMLInputElement).checked)"
        />
        <span>{{ td.text }}</span>
      </label>
    </div>
  </div>
</template>

<style scoped>
.pm {
  --line: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.1);
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  grid-template-rows: auto repeat(6, minmax(0, 1fr));
  height: var(--pm-height);
  border-top: 1px solid var(--line);
  border-left: 1px solid var(--line);
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.pm__weekday {
  font-size: 0.72rem;
  text-transform: uppercase;
  opacity: 0.6;
  padding: 4px 6px;
  border-right: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}
.pm__cell {
  border-right: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
  padding: 2px 3px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  overflow: hidden;
}
.pm__cell--editable {
  cursor: copy;
}
.pm__cell--editable:hover {
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.03);
}
.pm__cell--outside > * {
  opacity: 0.5;
}
.pm__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 4px;
  flex-shrink: 0;
  min-width: 0;
}
.pm__daynum {
  all: unset;
  font-size: 0.78rem;
  width: 24px;
  height: 24px;
  display: grid;
  place-items: center;
  border-radius: 50%;
  cursor: pointer;
  flex-shrink: 0;
}
.pm__daynum:hover {
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.08);
}
.pm__cell--today .pm__daynum {
  background: rgb(var(--v-theme-primary, 25, 118, 210));
  color: rgb(var(--v-theme-on-primary, 255, 255, 255));
  font-weight: 600;
}
.pm__chip,
.pm__more {
  all: unset;
  font-size: 0.72rem;
  line-height: 1.4;
  padding: 0 5px;
  border-radius: 4px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  cursor: pointer;
  flex-shrink: 0;
}
.pm__chip {
  border-left: 3px solid var(--ev);
  background: color-mix(in srgb, var(--ev) 14%, transparent);
}
.pm__chip--allday {
  background: var(--ev);
  color: #fff;
  border-left-color: transparent;
}
.pm__chip--cont {
  border-top-left-radius: 0;
  border-bottom-left-radius: 0;
  opacity: 0.85;
}
.pm__time {
  opacity: 0.75;
  margin-right: 4px;
  font-variant-numeric: tabular-nums;
}
.pm__icon {
  margin-right: 2px;
  vertical-align: -1px;
}
.pm__todo {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 0.72rem;
  line-height: 1.4;
  padding: 0 3px;
  min-width: 0;
  flex-shrink: 0;
  cursor: default;
}
.pm__todo span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.pm__todo input {
  margin: 0;
  width: 12px;
  height: 12px;
  accent-color: rgb(var(--v-theme-warning, 251, 140, 0));
  flex-shrink: 0;
}
.pm__todo--done span {
  text-decoration: line-through;
  opacity: 0.55;
}
.pm__more {
  opacity: 0.7;
  font-size: 0.68rem;
  padding: 0 4px;
}
.pm__more:hover {
  text-decoration: underline;
}
.pm__chip:focus-visible,
.pm__more:focus-visible,
.pm__daynum:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
}
</style>
