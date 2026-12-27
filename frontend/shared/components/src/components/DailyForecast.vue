<script setup lang="ts">
import { computed } from 'vue'
import type { DailyWeatherPoint } from '../types'
import { formatWeekday } from '../utils/format'
import { formatNumber } from '../utils/math'
import WeatherIcon from './WeatherIcon.vue'

const props = withDefaults(
  defineProps<{
    days: readonly DailyWeatherPoint[]
    temperatureUnit?: string
    locale?: string
    /** Label of the first row (e.g. Today) */
    todayLabel?: string
  }>(),
  { temperatureUnit: '°', locale: undefined, todayLabel: 'Today' },
)

// Common scale for all temperature range bars
const range = computed(() => {
  const lows = props.days.map((d) => d.temperatureMin).filter((v): v is number => v !== null && v !== undefined)
  const highs = props.days.map((d) => d.temperatureMax).filter((v): v is number => v !== null && v !== undefined)
  const lo = lows.length ? Math.min(...lows) : 0
  const hi = highs.length ? Math.max(...highs) : 1
  return { lo, hi: hi > lo ? hi : lo + 1 }
})
function bar(d: DailyWeatherPoint): { left: string; width: string } | null {
  if (d.temperatureMin === null || d.temperatureMin === undefined || d.temperatureMax === null || d.temperatureMax === undefined) return null
  const { lo, hi } = range.value
  const left = ((d.temperatureMin - lo) / (hi - lo)) * 100
  return { left: `${left}%`, width: `${Math.max(2, ((d.temperatureMax - d.temperatureMin) / (hi - lo)) * 100)}%` }
}
const n = (v: number | null | undefined) => (v === null || v === undefined ? '–' : formatNumber(v, 0, props.locale))
</script>

<template>
  <ul class="daily" role="list">
    <li v-for="(d, i) in days" :key="d.date" class="daily__row">
      <span class="daily__day">{{ i === 0 ? todayLabel : formatWeekday(d.date, locale) }}</span>
      <WeatherIcon :condition="d.condition" :size="24" />
      <span class="daily__rain">
        <template v-if="(d.precipitationProbabilityMax ?? 0) >= 10">{{ n(d.precipitationProbabilityMax) }} %</template>
      </span>
      <span class="daily__low">{{ n(d.temperatureMin) }}{{ temperatureUnit }}</span>
      <span class="daily__track" aria-hidden="true">
        <span v-if="bar(d)" class="daily__bar" :style="bar(d)!" />
      </span>
      <span class="daily__high">{{ n(d.temperatureMax) }}{{ temperatureUnit }}</span>
    </li>
  </ul>
</template>

<style scoped>
.daily {
  margin: 0;
  padding: 0;
  list-style: none;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-variant-numeric: tabular-nums;
}
.daily__row {
  display: grid;
  grid-template-columns: 64px 28px 44px 36px 1fr 36px;
  align-items: center;
  gap: 8px;
  padding: 6px 0;
  border-bottom: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
.daily__row:last-child {
  border-bottom: 0;
}
.daily__day {
  font-size: 0.875rem;
}
.daily__rain {
  font-size: 0.75rem;
  color: rgb(var(--v-theme-info, 33, 150, 243));
}
.daily__low {
  text-align: right;
  opacity: 0.6;
}
.daily__high {
  font-weight: 600;
}
.daily__track {
  position: relative;
  height: 6px;
  border-radius: 3px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.08);
}
.daily__bar {
  position: absolute;
  top: 0;
  bottom: 0;
  border-radius: 3px;
  background: rgb(var(--v-theme-warning, 251, 140, 0));
}
</style>
