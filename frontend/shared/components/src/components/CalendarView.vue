<script setup lang="ts">
import { computed, watch } from 'vue'
import type { CalendarEventInput, CalendarViewMode } from '../types'
import {
  addDays,
  dayKey,
  eventsOnDay,
  layoutDay,
  monthGrid,
  placeEvents,
  sameDay,
  startOfDay,
  startOfWeek,
  visibleRange,
  type PlacedEvent,
} from '../utils/calendar-grid'
import { resolveColor } from '../utils/color'

const props = withDefaults(
  defineProps<{
    events: CalendarEventInput[]
    locale?: string
    weekStart?: 0 | 1
    /** Visible hours in week view */
    dayStartHour?: number
    dayEndHour?: number
    agendaDays?: number
    maxEventsPerDay?: number
    height?: number
    loading?: boolean
    /** Reference "now" (injectable for tests/demos) */
    now?: Date
    labels?: Partial<{ today: string; month: string; week: string; agenda: string; more: string; allDay: string; empty: string }>
  }>(),
  {
    locale: undefined,
    weekStart: 1,
    dayStartHour: 7,
    dayEndHour: 22,
    agendaDays: 14,
    maxEventsPerDay: 3,
    height: 560,
    loading: false,
    now: undefined,
    labels: () => ({}),
  },
)

const emit = defineEmits<{
  eventClick: [event: CalendarEventInput]
  dateClick: [date: Date]
  rangeChange: [range: { start: Date; end: Date; view: CalendarViewMode }]
}>()

const focus = defineModel<Date>({ default: () => new Date() })
const view = defineModel<CalendarViewMode>('view', { default: 'month' })

const t = computed(() => ({
  today: 'Today',
  month: 'Month',
  week: 'Week',
  agenda: 'Agenda',
  more: '+{n} more',
  allDay: 'All day',
  empty: 'No events',
  ...props.labels,
}))

const today = computed(() => startOfDay(props.now ?? new Date()))
const placed = computed(() => placeEvents(props.events))
const range = computed(() => visibleRange(focus.value, view.value, props.weekStart, props.agendaDays))

// Parent fetches data for the visible range
watch(range, (r) => emit('rangeChange', { ...r, view: view.value }), { immediate: true })

// -----------------------------------------------------------------------------
// Formatting
// -----------------------------------------------------------------------------
const fmt = (opts: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat(props.locale, opts)
const titleFmt = computed(() => fmt({ month: 'long', year: 'numeric' }))
const weekdayFmt = computed(() => fmt({ weekday: 'short' }))
const timeFmt = computed(() => fmt({ hour: '2-digit', minute: '2-digit' }))
const agendaDayFmt = computed(() => fmt({ weekday: 'long', day: 'numeric', month: 'long' }))
const shortDayFmt = computed(() => fmt({ day: 'numeric', month: 'short' }))

const title = computed(() => {
  if (view.value === 'week') {
    const start = startOfWeek(focus.value, props.weekStart)
    return `${shortDayFmt.value.format(start)} – ${shortDayFmt.value.format(addDays(start, 6))} ${start.getFullYear()}`
  }
  return titleFmt.value.format(focus.value)
})

const weekdays = computed(() =>
  Array.from({ length: 7 }, (_, i) => weekdayFmt.value.format(addDays(startOfWeek(new Date(2024, 0, 10), props.weekStart), i))),
)

const colorOf = (e: CalendarEventInput) => resolveColor(e.color ?? 'primary')
const timeOf = (e: PlacedEvent) => timeFmt.value.format(e.startDate)
const describe = (e: PlacedEvent) =>
  `${e.title}, ${e.allDay ? t.value.allDay : `${timeFmt.value.format(e.startDate)}–${timeFmt.value.format(e.endDate)}`}${e.location ? `, ${e.location}` : ''}`

// -----------------------------------------------------------------------------
// Navigation
// -----------------------------------------------------------------------------
function shift(direction: -1 | 1): void {
  const f = focus.value
  focus.value =
    view.value === 'month'
      ? new Date(f.getFullYear(), f.getMonth() + direction, 1)
      : addDays(f, direction * (view.value === 'week' ? 7 : props.agendaDays))
}
function goToday(): void {
  focus.value = new Date(today.value)
}

// -----------------------------------------------------------------------------
// View models
// -----------------------------------------------------------------------------
const month = computed(() =>
  monthGrid(focus.value, props.weekStart).map((week) =>
    week.map((day) => {
      const events = eventsOnDay(placed.value, day)
      return {
        day,
        key: dayKey(day),
        events: events.slice(0, props.maxEventsPerDay),
        hidden: Math.max(0, events.length - props.maxEventsPerDay),
        outside: day.getMonth() !== focus.value.getMonth(),
        isToday: sameDay(day, today.value),
      }
    }),
  ),
)

const hours = computed(() => Array.from({ length: props.dayEndHour - props.dayStartHour }, (_, i) => props.dayStartHour + i))
const week = computed(() => {
  const start = startOfWeek(focus.value, props.weekStart)
  return Array.from({ length: 7 }, (_, i) => {
    const day = addDays(start, i)
    const events = eventsOnDay(placed.value, day)
    return {
      day,
      key: dayKey(day),
      isToday: sameDay(day, today.value),
      allDay: events.filter((e) => e.allDay),
      timed: layoutDay(events, day, props.dayStartHour, props.dayEndHour),
    }
  })
})

const nowLine = computed(() => {
  const now = props.now ?? new Date()
  const fraction = (now.getHours() + now.getMinutes() / 60 - props.dayStartHour) / (props.dayEndHour - props.dayStartHour)
  return fraction >= 0 && fraction <= 1 ? fraction : null
})

const agenda = computed(() =>
  Array.from({ length: props.agendaDays }, (_, i) => addDays(startOfDay(focus.value), i))
    .map((day) => ({ day, key: dayKey(day), isToday: sameDay(day, today.value), events: eventsOnDay(placed.value, day) }))
    .filter((d) => d.events.length > 0),
)

function moreLabel(n: number): string {
  return t.value.more.replace('{n}', String(n))
}

function openDay(day: Date): void {
  emit('dateClick', day)
}
</script>

<template>
  <div class="cal" :style="{ '--cal-height': `${height}px` }">
    <div class="cal__toolbar">
      <v-btn variant="outlined" size="small" data-testid="cal-today" @click="goToday">{{ t.today }}</v-btn>
      <v-btn icon="mdi-chevron-left" variant="text" size="small" aria-label="Previous" data-testid="cal-prev" @click="shift(-1)" />
      <v-btn icon="mdi-chevron-right" variant="text" size="small" aria-label="Next" data-testid="cal-next" @click="shift(1)" />
      <h3 class="cal__title" aria-live="polite" data-testid="cal-title">{{ title }}</h3>
      <v-progress-circular v-if="loading" indeterminate size="18" width="2" color="primary" />
      <v-spacer />
      <v-btn-toggle v-model="view" mandatory density="compact" variant="outlined" divided color="primary">
        <v-btn value="month" size="small">{{ t.month }}</v-btn>
        <v-btn value="week" size="small">{{ t.week }}</v-btn>
        <v-btn value="agenda" size="small">{{ t.agenda }}</v-btn>
      </v-btn-toggle>
    </div>

    <!-- Month ------------------------------------------------------------------>
    <div v-if="view === 'month'" class="cal__month" role="grid" :aria-label="title">
      <div v-for="w in weekdays" :key="w" class="cal__weekday" role="columnheader">{{ w }}</div>
      <template v-for="(row, ri) in month" :key="ri">
        <div
          v-for="cell in row"
          :key="cell.key"
          role="gridcell"
          class="cal__cell"
          :class="{ 'cal__cell--outside': cell.outside, 'cal__cell--today': cell.isToday }"
          :data-date="cell.key"
          @click="openDay(cell.day)"
        >
          <span class="cal__daynum">{{ cell.day.getDate() }}</span>
          <button
            v-for="e in cell.events"
            :key="e.id"
            type="button"
            class="cal__chip"
            :class="{ 'cal__chip--allday': e.allDay }"
            :style="{ '--ev': colorOf(e) }"
            :title="describe(e)"
            @click.stop="emit('eventClick', e)"
          >
            <span v-if="!e.allDay" class="cal__chip-time">{{ timeOf(e) }}</span>{{ e.title }}
          </button>
          <span v-if="cell.hidden" class="cal__more">{{ moreLabel(cell.hidden) }}</span>
        </div>
      </template>
    </div>

    <!-- Week ------------------------------------------------------------------->
    <div v-else-if="view === 'week'" class="cal__week">
      <div class="cal__week-head">
        <div />
        <div v-for="d in week" :key="d.key" class="cal__week-day" :class="{ 'cal__week-day--today': d.isToday }">
          <span>{{ weekdayFmt.format(d.day) }}</span>
          <strong>{{ d.day.getDate() }}</strong>
        </div>
        <div class="cal__allday-label">{{ t.allDay }}</div>
        <div v-for="d in week" :key="`ad-${d.key}`" class="cal__allday">
          <button
            v-for="e in d.allDay"
            :key="e.id"
            type="button"
            class="cal__chip cal__chip--allday"
            :style="{ '--ev': colorOf(e) }"
            :title="describe(e)"
            @click="emit('eventClick', e)"
          >
            {{ e.title }}
          </button>
        </div>
      </div>
      <div class="cal__week-body">
        <div class="cal__hours">
          <div v-for="h in hours" :key="h" class="cal__hour">{{ String(h).padStart(2, '0') }}:00</div>
        </div>
        <div v-for="d in week" :key="`col-${d.key}`" class="cal__col" :class="{ 'cal__col--today': d.isToday }">
          <div v-for="h in hours" :key="h" class="cal__slot" />
          <button
            v-for="item in d.timed"
            :key="item.event.id"
            type="button"
            class="cal__block"
            :style="{
              '--ev': colorOf(item.event),
              top: `${item.top * 100}%`,
              height: `${item.height * 100}%`,
              left: `${(item.column / item.columns) * 100}%`,
              width: `${100 / item.columns}%`,
            }"
            :title="describe(item.event)"
            @click="emit('eventClick', item.event)"
          >
            <strong>{{ item.event.title }}</strong>
            <span>{{ timeOf(item.event) }}</span>
          </button>
          <div v-if="d.isToday && nowLine !== null" class="cal__now" :style="{ top: `${nowLine * 100}%` }" />
        </div>
      </div>
    </div>

    <!-- Agenda ----------------------------------------------------------------->
    <div v-else class="cal__agenda">
      <section v-for="d in agenda" :key="d.key" class="cal__agenda-day">
        <h4 :class="{ 'cal__agenda-today': d.isToday }">{{ agendaDayFmt.format(d.day) }}</h4>
        <button
          v-for="e in d.events"
          :key="e.id"
          type="button"
          class="cal__agenda-item"
          :style="{ '--ev': colorOf(e) }"
          @click="emit('eventClick', e)"
        >
          <span class="cal__agenda-time">{{ e.allDay ? t.allDay : `${timeOf(e)} – ${timeFmt.format(e.endDate)}` }}</span>
          <span class="cal__agenda-title">{{ e.title }}</span>
          <span v-if="e.location" class="cal__agenda-loc">{{ e.location }}</span>
        </button>
      </section>
      <p v-if="agenda.length === 0" class="cal__empty">{{ t.empty }}</p>
    </div>
  </div>
</template>

<style scoped>
.cal {
  --line: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.1);
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.cal__toolbar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px;
}
.cal__title {
  font-size: 1.1rem;
  font-weight: 500;
  margin: 0 8px;
  text-transform: capitalize;
}
/* Month */
.cal__month {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  grid-template-rows: auto repeat(6, minmax(0, 1fr));
  height: var(--cal-height);
  border-top: 1px solid var(--line);
  border-left: 1px solid var(--line);
}
.cal__weekday {
  font-size: 0.75rem;
  text-transform: uppercase;
  opacity: 0.6;
  padding: 4px 6px;
  border-right: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}
.cal__cell {
  border-right: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
  padding: 2px 3px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  overflow: hidden;
  cursor: pointer;
}
.cal__cell:hover {
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.03);
}
.cal__cell--outside {
  opacity: 0.45;
}
.cal__daynum {
  font-size: 0.8rem;
  width: 24px;
  height: 24px;
  display: grid;
  place-items: center;
  border-radius: 50%;
  align-self: flex-start;
}
.cal__cell--today .cal__daynum {
  background: rgb(var(--v-theme-primary, 25, 118, 210));
  color: rgb(var(--v-theme-on-primary, 255, 255, 255));
  font-weight: 600;
}
.cal__chip {
  all: unset;
  font-size: 0.72rem;
  line-height: 1.35;
  padding: 1px 5px;
  border-radius: 4px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  cursor: pointer;
  border-left: 3px solid var(--ev);
  background: color-mix(in srgb, var(--ev) 14%, transparent);
}
.cal__chip--allday {
  background: var(--ev);
  color: #fff;
  border-left-color: transparent;
}
.cal__chip:focus-visible,
.cal__block:focus-visible,
.cal__agenda-item:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
}
.cal__chip-time {
  opacity: 0.75;
  margin-right: 4px;
  font-variant-numeric: tabular-nums;
}
.cal__more {
  font-size: 0.7rem;
  opacity: 0.7;
  padding-left: 4px;
}
/* Week */
.cal__week {
  display: flex;
  flex-direction: column;
  height: var(--cal-height);
  border: 1px solid var(--line);
}
.cal__week-head {
  display: grid;
  grid-template-columns: 64px repeat(7, minmax(0, 1fr));
  border-bottom: 1px solid var(--line);
}
.cal__week-day {
  display: flex;
  flex-direction: column;
  align-items: center;
  font-size: 0.75rem;
  padding: 4px;
}
.cal__week-day strong {
  font-size: 1.1rem;
}
.cal__week-day--today strong {
  color: rgb(var(--v-theme-primary, 25, 118, 210));
}
.cal__allday-label {
  font-size: 0.65rem;
  opacity: 0.6;
  padding: 2px 4px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  border-top: 1px solid var(--line);
}
.cal__allday {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 2px;
  border-top: 1px solid var(--line);
  border-left: 1px solid var(--line);
  min-height: 24px;
  min-width: 0;
}
.cal__week-body {
  flex: 1;
  display: grid;
  grid-template-columns: 64px repeat(7, minmax(0, 1fr));
  overflow-y: auto;
  min-height: 0;
}
.cal__hours,
.cal__col {
  display: grid;
  grid-auto-rows: minmax(36px, 1fr);
  position: relative;
}
.cal__hour {
  font-size: 0.65rem;
  opacity: 0.6;
  text-align: right;
  padding: 2px 6px 0 0;
}
.cal__col {
  border-left: 1px solid var(--line);
}
.cal__col--today {
  background: rgba(var(--v-theme-primary, 25, 118, 210), 0.04);
}
.cal__slot {
  border-top: 1px solid var(--line);
}
.cal__block {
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
}
.cal__now {
  position: absolute;
  left: 0;
  right: 0;
  height: 2px;
  background: rgb(var(--v-theme-error, 176, 0, 32));
  z-index: 2;
}
/* Agenda */
.cal__agenda {
  max-height: var(--cal-height);
  overflow-y: auto;
}
.cal__agenda-day h4 {
  font-size: 0.85rem;
  font-weight: 600;
  margin: 12px 0 4px;
  text-transform: capitalize;
}
.cal__agenda-today {
  color: rgb(var(--v-theme-primary, 25, 118, 210));
}
.cal__agenda-item {
  all: unset;
  box-sizing: border-box;
  display: grid;
  grid-template-columns: 130px 1fr auto;
  gap: 8px;
  width: 100%;
  padding: 6px 8px;
  margin-bottom: 4px;
  border-radius: 6px;
  border-left: 4px solid var(--ev);
  background: color-mix(in srgb, var(--ev) 8%, transparent);
  font-size: 0.85rem;
  cursor: pointer;
}
.cal__agenda-time {
  opacity: 0.7;
  font-variant-numeric: tabular-nums;
}
.cal__agenda-loc {
  opacity: 0.6;
  font-size: 0.8rem;
}
.cal__empty {
  opacity: 0.6;
  padding: 24px;
  text-align: center;
}
@media (max-width: 600px) {
  .cal__agenda-item {
    grid-template-columns: 1fr;
  }
}
</style>
