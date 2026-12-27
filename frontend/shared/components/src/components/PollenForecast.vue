<script setup lang="ts">
import { computed } from 'vue'
import type { PollenDayLevels, PollenSpecies } from '../types'
import { pollenLevel } from '../utils/environment'
import { formatWeekday } from '../utils/format'
import { formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    days: readonly PollenDayLevels[]
    species?: readonly PollenSpecies[]
    /** Hide species without any value in the period */
    hideEmpty?: boolean
    locale?: string
    labels?: Partial<Record<PollenSpecies | 'none' | 'low' | 'moderate' | 'high' | 'veryHigh' | 'empty' | 'today', string>>
  }>(),
  {
    species: () => ['alder', 'birch', 'grass', 'mugwort', 'olive', 'ragweed'],
    hideEmpty: true,
    locale: undefined,
    labels: () => ({}),
  },
)

const t = computed(() => ({
  alder: 'Alder',
  birch: 'Birch',
  grass: 'Grass',
  mugwort: 'Mugwort',
  olive: 'Olive',
  ragweed: 'Ragweed',
  none: 'None',
  low: 'Low',
  moderate: 'Moderate',
  high: 'High',
  veryHigh: 'Very high',
  empty: 'No pollen data (outside the season or region)',
  today: 'Today',
  ...props.labels,
}))

const LEVELS = ['none', 'low', 'moderate', 'high', 'veryHigh'] as const

const rows = computed(() =>
  props.species
    .filter((s) => !props.hideEmpty || props.days.some((d) => (d[s] ?? 0) > 0))
    .map((s) => ({ species: s, cells: props.days.map((d) => ({ value: d[s], level: pollenLevel(s, d[s]) })) })),
)
const levelName = (level: number) => (level < 0 ? '–' : t.value[LEVELS[level]!])
</script>

<template>
  <div class="pollen">
    <p v-if="!rows.length" class="pollen__empty">{{ t.empty }}</p>
    <table v-else class="pollen__table">
      <thead>
        <tr>
          <th />
          <th v-for="(d, i) in days" :key="d.date" scope="col">{{ i === 0 ? t.today : formatWeekday(d.date, locale) }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="r in rows" :key="r.species">
          <th scope="row">{{ t[r.species] }}</th>
          <td
            v-for="(c, i) in r.cells"
            :key="i"
            :class="`pollen__cell--${c.level}`"
            :title="c.value === null || c.value === undefined ? '' : `${formatNumber(c.value, 0, locale)} grains/m³`"
            :data-testid="`pollen-${r.species}-${i}`"
          >
            {{ levelName(c.level) }}
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.pollen {
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  overflow-x: auto;
}
.pollen__empty {
  margin: 0;
  font-size: 0.875rem;
  opacity: 0.65;
}
.pollen__table {
  width: 100%;
  border-collapse: separate;
  border-spacing: 2px;
  font-size: 0.75rem;
}
.pollen__table th {
  font-weight: 500;
  text-align: left;
  opacity: 0.75;
}
.pollen__table td {
  padding: 4px 6px;
  text-align: center;
  border-radius: 2px;
  white-space: nowrap;
}
.pollen__cell---1,
.pollen__cell--0 {
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.05);
}
.pollen__cell--1 {
  background: rgba(var(--v-theme-success, 76, 175, 80), 0.3);
}
.pollen__cell--2 {
  background: rgba(var(--v-theme-warning, 251, 140, 0), 0.35);
}
.pollen__cell--3 {
  background: rgba(var(--v-theme-error, 176, 0, 32), 0.35);
}
.pollen__cell--4 {
  background: rgba(var(--v-theme-error, 176, 0, 32), 0.7);
  color: #fff;
}
</style>
