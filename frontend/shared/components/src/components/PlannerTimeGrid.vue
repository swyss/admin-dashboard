<script setup lang="ts">
import { computed } from 'vue'
import type { PlannerEvent, PlannerTodo } from '../types'
import { addDays, dayKey, eventsOnDay, layoutDay, sameDay, startOfDay } from '../utils/calendar-grid'
import { resolveColor } from '../utils/color'
import { PLANNER_LABELS_EN, placePlanner, todosOnDay, type PlacedPlannerEvent, type PlannerLabels } from '../utils/planner'

/** Time grid for one day or a week: all-day row with todos, timed blocks side by side when overlapping. */
const props = withDefaults(
  defineProps<{
    events: PlannerEvent[]
    todos?: PlannerTodo[]
    /** First visible day */
    start: Date
    days?: number
    locale?: string
    dayStartHour?: number
    dayEndHour?: number
    /** Click granularity for new appointments */
    snapMinutes?: number
    showTodos?: boolean
    readonly?: boolean
    height?: number
    now?: Date
    labels?: Partial<PlannerLabels>
  }>(),
  {
    todos: () => [],
    days: 7,
    locale: undefined,
    dayStartHour: 7,
    dayEndHour: 22,
    snapMinutes: 30,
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
const now = computed(() => props.now ?? new Date())
const placed = computed(() => placePlanner(props.events))
const fmt = (o: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat(props.locale, o)
const weekdayFmt = computed(() => fmt({ weekday: props.days === 1 ? 'long' : 'short' }))
const timeFmt = computed(() => fmt({ hour: '2-digit', minute: '2-digit' }))
const longFmt = computed(() => fmt({ weekday: 'long', day: 'numeric', month: 'long' }))

const fromHour = computed(() => Math.max(0, Math.min(23, props.dayStartHour)))
const toHour = computed(() => Math.max(fromHour.value + 1, Math.min(24, props.dayEndHour)))
const hours = computed(() => Array.from({ length: toHour.value - fromHour.value }, (_, i) => fromHour.value + i))

const columns = computed(() =>
  Array.from({ length: props.days }, (_, i) => {
    const day = addDays(startOfDay(props.start), i)
    const events = eventsOnDay(placed.value, day)
    const timed = layoutDay(events, day, fromHour.value, toHour.value)
    const visible = new Set(timed.map((l) => l.event.id))
    return {
      day,
      key: dayKey(day),
      isToday: sameDay(day, now.value),
      allDay: events.filter((e) => e.allDay),
      // Timed events outside the visible hours are listed in the all-day row
      outside: events.filter((e) => !e.allDay && !visible.has(e.id)),
      todos: props.showTodos ? todosOnDay(props.todos, day) : [],
      timed,
    }
  }),
)

const nowLine = computed(() => {
  const n = now.value
  const fraction = (n.getHours() + n.getMinutes() / 60 - fromHour.value) / (toHour.value - fromHour.value)
  return fraction >= 0 && fraction <= 1 ? fraction : null
})

const colorOf = (e: PlannerEvent) => resolveColor(e.color || 'primary')
const range = (e: PlacedPlannerEvent) => `${timeFmt.value.format(e.startDate)}–${timeFmt.value.format(e.endDate)}`
const describe = (e: PlacedPlannerEvent) => `${e.title}, ${e.allDay ? t.value.allDay : range(e)}${e.location ? `, ${e.location}` : ''}`
const gridColumns = computed(() => `56px repeat(${props.days}, minmax(0, 1fr))`)

function onColumn(day: Date, event: MouseEvent): void {
  if (props.readonly) return
  const rect = (event.currentTarget as HTMLElement).getBoundingClientRect()
  const fraction = rect.height > 0 ? Math.min(Math.max((event.clientY - rect.top) / rect.height, 0), 0.9999) : 0
  const minutes = fromHour.value * 60 + fraction * (toHour.value - fromHour.value) * 60
  const snapped = Math.floor(minutes / props.snapMinutes) * props.snapMinutes
  emit('slotClick', new Date(day.getFullYear(), day.getMonth(), day.getDate(), 0, snapped), false)
}
</script>

<template>
  <div class="ptg" :style="{ '--ptg-height': `${height}px`, '--ptg-cols': gridColumns }">
    <div class="ptg__head">
      <div />
      <button
        v-for="c in columns"
        :key="c.key"
        type="button"
        class="ptg__dayhead"
        :class="{ 'ptg__dayhead--today': c.isToday }"
        :aria-label="longFmt.format(c.day)"
        @click="emit('dateClick', c.day)"
      >
        <span>{{ weekdayFmt.format(c.day) }}</span>
        <strong>{{ c.day.getDate() }}</strong>
      </button>
      <div class="ptg__allday-label">{{ t.allDay }}</div>
      <div v-for="c in columns" :key="`ad-${c.key}`" class="ptg__allday" @click="!readonly && emit('slotClick', c.day, true)">
        <button
          v-for="e in c.allDay"
          :key="e.id"
          type="button"
          class="ptg__chip ptg__chip--allday"
          :style="{ '--ev': colorOf(e) }"
          :title="describe(e)"
          data-testid="planner-event"
          @click.stop="emit('eventClick', e)"
        >
          {{ e.title }}
        </button>
        <button
          v-for="e in c.outside"
          :key="e.id"
          type="button"
          class="ptg__chip"
          :style="{ '--ev': colorOf(e) }"
          :title="describe(e)"
          data-testid="planner-event"
          @click.stop="emit('eventClick', e)"
        >
          {{ timeFmt.format(e.startDate) }} {{ e.title }}
        </button>
        <label v-for="td in c.todos" :key="td.id" class="ptg__todo" :class="{ 'ptg__todo--done': td.done }" @click.stop>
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

    <div class="ptg__body">
      <div class="ptg__hours">
        <div v-for="h in hours" :key="h" class="ptg__hour">{{ String(h).padStart(2, '0') }}:00</div>
      </div>
      <div
        v-for="c in columns"
        :key="`col-${c.key}`"
        class="ptg__col"
        :class="{ 'ptg__col--today': c.isToday, 'ptg__col--editable': !readonly }"
        :data-date="c.key"
        @click="onColumn(c.day, $event)"
      >
        <div v-for="h in hours" :key="h" class="ptg__slot" />
        <button
          v-for="item in c.timed"
          :key="item.event.id"
          type="button"
          class="ptg__block"
          :class="{ 'ptg__block--short': item.height < 0.06 }"
          :style="{
            '--ev': colorOf(item.event),
            top: `${item.top * 100}%`,
            height: `${item.height * 100}%`,
            left: `${(item.column / item.columns) * 100}%`,
            width: `${100 / item.columns}%`,
          }"
          :title="describe(item.event)"
          data-testid="planner-event"
          @click.stop="emit('eventClick', item.event)"
        >
          <strong>
            <v-icon v-if="item.event.recurring" icon="mdi-repeat" size="10" />
            {{ item.event.title }}
          </strong>
          <span>{{ range(item.event) }}</span>
          <span v-if="item.event.location && days === 1" class="ptg__loc">{{ item.event.location }}</span>
        </button>
        <div v-if="c.isToday && nowLine !== null" class="ptg__now" :style="{ top: `${nowLine * 100}%` }" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.ptg {
  --line: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.1);
  display: flex;
  flex-direction: column;
  height: var(--ptg-height);
  border: 1px solid var(--line);
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.ptg__head {
  display: grid;
  grid-template-columns: var(--ptg-cols);
  border-bottom: 1px solid var(--line);
  max-height: 40%;
  overflow-y: auto;
}
.ptg__dayhead {
  all: unset;
  display: flex;
  flex-direction: column;
  align-items: center;
  font-size: 0.72rem;
  padding: 4px;
  cursor: pointer;
  text-transform: capitalize;
}
.ptg__dayhead strong {
  font-size: 1.1rem;
}
.ptg__dayhead--today strong {
  color: rgb(var(--v-theme-primary, 25, 118, 210));
}
.ptg__dayhead:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
}
.ptg__allday-label {
  font-size: 0.65rem;
  opacity: 0.6;
  padding: 2px 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  border-top: 1px solid var(--line);
}
.ptg__allday {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 2px;
  border-top: 1px solid var(--line);
  border-left: 1px solid var(--line);
  min-height: 26px;
  min-width: 0;
}
.ptg__chip {
  all: unset;
  font-size: 0.72rem;
  line-height: 1.4;
  padding: 0 5px;
  border-radius: 4px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  cursor: pointer;
  border-left: 3px solid var(--ev);
  background: color-mix(in srgb, var(--ev) 14%, transparent);
}
.ptg__chip--allday {
  background: var(--ev);
  color: #fff;
  border-left-color: transparent;
}
.ptg__todo {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 0.72rem;
  min-width: 0;
}
.ptg__todo span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.ptg__todo input {
  margin: 0;
  accent-color: rgb(var(--v-theme-warning, 251, 140, 0));
  flex-shrink: 0;
}
.ptg__todo--done span {
  text-decoration: line-through;
  opacity: 0.55;
}
.ptg__body {
  flex: 1;
  display: grid;
  grid-template-columns: var(--ptg-cols);
  overflow-y: auto;
  min-height: 0;
}
.ptg__hours,
.ptg__col {
  display: grid;
  grid-auto-rows: minmax(36px, 1fr);
  position: relative;
}
.ptg__hour {
  font-size: 0.65rem;
  opacity: 0.6;
  text-align: right;
  padding: 2px 6px 0 0;
  font-variant-numeric: tabular-nums;
}
.ptg__col {
  border-left: 1px solid var(--line);
}
.ptg__col--editable {
  cursor: copy;
}
.ptg__col--today {
  background: rgba(var(--v-theme-primary, 25, 118, 210), 0.04);
}
.ptg__slot {
  border-top: 1px solid var(--line);
}
.ptg__block {
  all: unset;
  position: absolute;
  box-sizing: border-box;
  padding: 2px 4px;
  font-size: 0.7rem;
  line-height: 1.25;
  overflow: hidden;
  border-radius: 4px;
  border: 1px solid rgb(var(--v-theme-surface, 255, 255, 255));
  background: var(--ev);
  color: #fff;
  display: flex;
  flex-direction: column;
  cursor: pointer;
  z-index: 1;
}
.ptg__block--short {
  flex-direction: row;
  gap: 4px;
  white-space: nowrap;
}
.ptg__block > * {
  flex-shrink: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.ptg__loc {
  opacity: 0.85;
}
.ptg__block:focus-visible,
.ptg__chip:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
}
.ptg__now {
  position: absolute;
  left: 0;
  right: 0;
  height: 2px;
  background: rgb(var(--v-theme-error, 176, 0, 32));
  z-index: 2;
  pointer-events: none;
}
</style>
