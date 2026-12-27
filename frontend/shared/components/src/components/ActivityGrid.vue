<script setup lang="ts">
import { computed } from 'vue'
import type { ActivityDatum } from '../types'
import { buildCalendar } from '../utils/calendar'
import { resolveColor } from '../utils/color'

const props = withDefaults(
  defineProps<{
    data: ActivityDatum[]
    levels?: number
    color?: string
    cellSize?: number
    gap?: number
    weekStart?: 0 | 1
    locale?: string
    unit?: string
    label?: string
    lessLabel?: string
    moreLabel?: string
  }>(),
  {
    levels: 5,
    color: 'success',
    cellSize: 12,
    gap: 3,
    weekStart: 1,
    locale: undefined,
    unit: 'events',
    label: 'Activity',
    lessLabel: 'Less',
    moreLabel: 'More',
  },
)

const emit = defineEmits<{ dayClick: [ActivityDatum] }>()

const calendar = computed(() => buildCalendar(props.data, props.levels, props.weekStart))
const base = computed(() => resolveColor(props.color))
const total = computed(() => props.data.reduce((s, d) => s + d.count, 0))

const cellColor = (level: number) =>
  level === 0
    ? 'rgba(var(--v-theme-on-surface, 0, 0, 0), 0.07)'
    : `color-mix(in srgb, ${base.value} ${Math.round(20 + (level / (props.levels - 1)) * 80)}%, transparent)`

const dateFmt = computed(() => new Intl.DateTimeFormat(props.locale, { dateStyle: 'medium', timeZone: 'UTC' }))
const monthFmt = computed(() => new Intl.DateTimeFormat(props.locale, { month: 'short', timeZone: 'UTC' }))
const weekdayFmt = computed(() => new Intl.DateTimeFormat(props.locale, { weekday: 'short', timeZone: 'UTC' }))

// Month label on the week containing the 1st of a month (and on the first week)
const monthLabels = computed(() =>
  calendar.value.weeks.map((week, i) => {
    const cell = week.find((c) => c.inRange && c.date.endsWith('-01')) ?? (i === 0 ? week.find((c) => c.inRange) : undefined)
    return cell ? monthFmt.value.format(new Date(cell.date)) : ''
  }),
)

// Weekday labels (show Mon/Wed/Fri style: every second row)
const weekdayLabels = computed(() =>
  Array.from({ length: 7 }, (_, i) => {
    const ref = Date.UTC(2024, 0, 7 + ((i + props.weekStart) % 7)) // 2024-01-07 is a Sunday
    return i % 2 === 1 ? weekdayFmt.value.format(new Date(ref)) : ''
  }),
)

const step = computed(() => props.cellSize + props.gap)
const width = computed(() => 32 + calendar.value.weeks.length * step.value)
const height = computed(() => 18 + 7 * step.value)

function describe(date: string, count: number): string {
  return `${dateFmt.value.format(new Date(date))}: ${count} ${props.unit}`
}
</script>

<template>
  <figure class="activity-grid">
    <div class="activity-grid__scroll">
      <svg :width="width" :height="height" role="img" :aria-label="`${label}: ${total} ${unit}`">
        <g transform="translate(32 12)">
          <text
            v-for="(m, i) in monthLabels"
            v-show="m"
            :key="`m-${i}`"
            :x="i * step"
            y="-2"
            class="activity-grid__text"
          >
            {{ m }}
          </text>
        </g>
        <g transform="translate(0 18)">
          <text
            v-for="(d, i) in weekdayLabels"
            :key="`d-${i}`"
            x="0"
            :y="i * step + cellSize - 2"
            class="activity-grid__text"
          >
            {{ d }}
          </text>
        </g>
        <g transform="translate(32 18)">
          <g v-for="(week, wi) in calendar.weeks" :key="wi" :transform="`translate(${wi * step} 0)`">
            <template v-for="(cell, di) in week" :key="cell.date">
              <rect
                v-if="cell.inRange"
                :y="di * step"
                :width="cellSize"
                :height="cellSize"
                rx="2"
                :fill="cellColor(cell.level)"
                class="activity-grid__cell"
                :data-level="cell.level"
                @click="emit('dayClick', { date: cell.date, count: cell.count })"
              >
                <title>{{ describe(cell.date, cell.count) }}</title>
              </rect>
            </template>
          </g>
        </g>
      </svg>
    </div>
    <figcaption class="activity-grid__legend">
      <span>{{ total }} {{ unit }}</span>
      <span class="activity-grid__scale">
        {{ lessLabel }}
        <span
          v-for="l in levels"
          :key="l"
          class="activity-grid__swatch"
          :style="{ background: cellColor(l - 1), width: `${cellSize}px`, height: `${cellSize}px` }"
        />
        {{ moreLabel }}
      </span>
    </figcaption>
  </figure>
</template>

<style scoped>
.activity-grid {
  margin: 0;
  max-width: 100%;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.activity-grid__scroll {
  overflow-x: auto;
}
.activity-grid__text {
  font-size: 9px;
  fill: currentColor;
  opacity: 0.6;
}
.activity-grid__cell {
  cursor: pointer;
}
.activity-grid__cell:hover {
  stroke: currentColor;
  stroke-width: 1;
}
.activity-grid__legend {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.75rem;
  opacity: 0.8;
  margin-top: 4px;
}
.activity-grid__scale {
  display: inline-flex;
  align-items: center;
  gap: 3px;
}
.activity-grid__swatch {
  display: inline-block;
  border-radius: 2px;
}
</style>
