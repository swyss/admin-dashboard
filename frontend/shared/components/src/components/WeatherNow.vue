<script setup lang="ts">
import { computed } from 'vue'
import type { WeatherNowData } from '../types'
import { formatNumber } from '../utils/math'
import WeatherIcon from './WeatherIcon.vue'

const props = withDefaults(
  defineProps<{
    data: WeatherNowData
    location?: string
    /** Condition texts keyed by condition name */
    conditionLabels?: Record<string, string>
    temperatureUnit?: string
    windUnit?: string
    locale?: string
    labels?: Partial<{
      feelsLike: string
      humidity: string
      dewPoint: string
      pressure: string
      cloudCover: string
      visibility: string
      precipitation: string
      wind: string
      gusts: string
      uv: string
    }>
  }>(),
  { location: '', conditionLabels: () => ({}), temperatureUnit: '°C', windUnit: 'km/h', locale: undefined, labels: () => ({}) },
)

const t = computed(() => ({
  feelsLike: 'Feels like',
  humidity: 'Humidity',
  dewPoint: 'Dew point',
  pressure: 'Pressure',
  cloudCover: 'Cloud cover',
  visibility: 'Visibility',
  precipitation: 'Precipitation',
  wind: 'Wind',
  gusts: 'Gusts',
  uv: 'UV index',
  ...props.labels,
}))

const n = (v: number | null | undefined, d = 0) => (v === null || v === undefined ? '–' : formatNumber(v, d, props.locale))
const conditionText = computed(() => (props.data.condition ? (props.conditionLabels[props.data.condition] ?? props.data.condition) : '–'))
const stats = computed(() => {
  const d = props.data
  const rows: { key: string; label: string; value: string }[] = [
    { key: 'humidity', label: t.value.humidity, value: `${n(d.humidity)} %` },
    { key: 'dewPoint', label: t.value.dewPoint, value: `${n(d.dewPoint, 1)} ${props.temperatureUnit}` },
    { key: 'pressure', label: t.value.pressure, value: `${n(d.pressure)} hPa` },
    { key: 'wind', label: t.value.wind, value: `${n(d.windSpeed)} ${props.windUnit}` },
    { key: 'gusts', label: t.value.gusts, value: `${n(d.windGusts)} ${props.windUnit}` },
    { key: 'cloudCover', label: t.value.cloudCover, value: `${n(d.cloudCover)} %` },
    { key: 'precipitation', label: t.value.precipitation, value: `${n(d.precipitation, 1)} mm` },
    {
      key: 'visibility',
      label: t.value.visibility,
      value: d.visibility === null || d.visibility === undefined ? '–' : `${n(d.visibility / 1000, 1)} km`,
    },
    { key: 'uv', label: t.value.uv, value: n(d.uvIndex, 1) },
  ]
  return rows
})
</script>

<template>
  <section class="wnow" :aria-label="`${location} ${conditionText}`.trim()">
    <div class="wnow__main">
      <WeatherIcon :condition="data.condition" :size="64" :label="conditionText" />
      <div>
        <div class="wnow__temp" data-testid="weather-now-temp">
          {{ n(data.temperature, 1) }}<span class="wnow__unit">{{ temperatureUnit }}</span>
        </div>
        <div class="wnow__cond">{{ conditionText }}</div>
        <div class="wnow__feels">{{ t.feelsLike }} {{ n(data.apparentTemperature, 1) }} {{ temperatureUnit }}</div>
      </div>
      <div v-if="location" class="wnow__loc">{{ location }}</div>
    </div>
    <dl class="wnow__stats">
      <div v-for="s in stats" :key="s.key" class="wnow__stat">
        <dt>{{ s.label }}</dt>
        <dd>{{ s.value }}</dd>
      </div>
    </dl>
  </section>
</template>

<style scoped>
.wnow {
  min-width: 300px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.wnow__main {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}
.wnow__temp {
  font-size: 2.5rem;
  font-weight: 600;
  line-height: 1;
  font-variant-numeric: tabular-nums;
}
.wnow__unit {
  font-size: 1.25rem;
  font-weight: 400;
  opacity: 0.6;
}
.wnow__cond {
  font-size: 1rem;
}
.wnow__feels {
  font-size: 0.8125rem;
  opacity: 0.65;
}
.wnow__loc {
  margin-left: auto;
  align-self: flex-start;
  font-size: 0.875rem;
  opacity: 0.7;
}
.wnow__stats {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  gap: 8px 16px;
  margin: 16px 0 0;
}
.wnow__stat dt {
  font-size: 0.75rem;
  opacity: 0.6;
}
.wnow__stat dd {
  margin: 0;
  font-size: 0.9375rem;
  font-variant-numeric: tabular-nums;
}
</style>
