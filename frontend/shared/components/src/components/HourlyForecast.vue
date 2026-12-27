<script setup lang="ts">
import type { HourlyWeatherPoint } from '../types'
import { formatTime } from '../utils/format'
import { formatNumber } from '../utils/math'
import WeatherIcon from './WeatherIcon.vue'

withDefaults(
  defineProps<{
    hours: readonly HourlyWeatherPoint[]
    temperatureUnit?: string
    locale?: string
    timeZone?: string
    /** Hide the precipitation probability below this value (%) */
    probabilityThreshold?: number
  }>(),
  { temperatureUnit: '°', locale: undefined, timeZone: undefined, probabilityThreshold: 10 },
)
</script>

<template>
  <ol class="hourly" role="list">
    <li v-for="h in hours" :key="h.time" class="hourly__item">
      <span class="hourly__time">{{ formatTime(h.time, 'hour', locale, timeZone) }}</span>
      <WeatherIcon :condition="h.condition" :size="26" />
      <span class="hourly__temp">
        {{ h.temperature === null || h.temperature === undefined ? '–' : formatNumber(h.temperature, 0, locale) }}{{ temperatureUnit }}
      </span>
      <span class="hourly__prob" :class="{ 'hourly__prob--hidden': (h.precipitationProbability ?? 0) < probabilityThreshold }">
        {{ formatNumber(h.precipitationProbability ?? 0, 0, locale) }} %
      </span>
    </li>
  </ol>
</template>

<style scoped>
.hourly {
  display: flex;
  gap: 4px;
  margin: 0;
  padding: 0 0 4px;
  overflow-x: auto;
  list-style: none;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.hourly__item {
  display: flex;
  flex: 0 0 52px;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  padding: 6px 0;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
  border-radius: 4px;
  font-variant-numeric: tabular-nums;
}
.hourly__time {
  font-size: 0.75rem;
  opacity: 0.65;
}
.hourly__temp {
  font-size: 0.9375rem;
  font-weight: 600;
}
.hourly__prob {
  font-size: 0.6875rem;
  color: rgb(var(--v-theme-info, 33, 150, 243));
}
.hourly__prob--hidden {
  visibility: hidden;
}
</style>
