<script setup lang="ts">
import { computed } from 'vue'
import type { WeatherConditionName, WeatherData } from '../types'
import { clamp, formatNumber } from '../utils/math'
import WeatherIcon from './WeatherIcon.vue'

const props = withDefaults(
  defineProps<{
    weather: WeatherData
    locale?: string
    hours?: number
    days?: number
    compact?: boolean
    conditionLabels?: Partial<Record<WeatherConditionName, string>>
    labels?: Partial<{ feelsLike: string; humidity: string; wind: string; pressure: string; uv: string; today: string; hourly: string; daily: string }>
  }>(),
  { locale: undefined, hours: 12, days: 7, compact: false, conditionLabels: () => ({}), labels: () => ({}) },
)

const DEFAULT_CONDITIONS: Record<WeatherConditionName, string> = {
  'clear-night': 'Clear',
  cloudy: 'Cloudy',
  exceptional: 'Exceptional',
  fog: 'Fog',
  hail: 'Hail',
  lightning: 'Thunderstorm',
  'lightning-rainy': 'Thunderstorm, rain',
  partlycloudy: 'Partly cloudy',
  pouring: 'Heavy rain',
  rainy: 'Rain',
  snowy: 'Snow',
  'snowy-rainy': 'Sleet',
  sunny: 'Sunny',
  windy: 'Windy',
  'windy-variant': 'Windy, cloudy',
}

const t = computed(() => ({
  feelsLike: 'Feels like',
  humidity: 'Humidity',
  wind: 'Wind',
  pressure: 'Pressure',
  uv: 'UV',
  today: 'Today',
  hourly: 'Hourly forecast',
  daily: 'Daily forecast',
  ...props.labels,
}))

const conditionText = (c: WeatherConditionName | null | undefined) =>
  c ? (props.conditionLabels[c] ?? DEFAULT_CONDITIONS[c]) : '–'

const unit = computed(() => props.weather.temperatureUnit ?? '°C')
const temp = (v: number | null | undefined, digits = 0) => (v === null || v === undefined ? '–' : `${formatNumber(v, digits, props.locale)}°`)

const hourFmt = computed(() => new Intl.DateTimeFormat(props.locale, { hour: '2-digit', minute: '2-digit' }))
const dayFmt = computed(() => new Intl.DateTimeFormat(props.locale, { weekday: 'short' }))

const hourly = computed(() => props.weather.hourly.slice(0, props.hours))
const daily = computed(() => props.weather.daily.slice(0, props.days))

// Temperature range bars relative to the whole week
const weekRange = computed(() => {
  const values = daily.value.flatMap((d) => [d.templow, d.temperature]).filter((v): v is number => typeof v === 'number')
  return values.length ? { lo: Math.min(...values), hi: Math.max(...values) } : { lo: 0, hi: 1 }
})
function bar(lo: number | null | undefined, hi: number | null | undefined) {
  const { lo: min, hi: max } = weekRange.value
  const span = Math.max(1, max - min)
  const from = clamp(((lo ?? hi ?? min) - min) / span, 0, 1)
  const to = clamp(((hi ?? lo ?? max) - min) / span, 0, 1)
  return { left: `${from * 100}%`, width: `${Math.max(4, (to - from) * 100)}%` }
}

// Compass direction from wind bearing
const COMPASS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
const compass = computed(() =>
  props.weather.windBearing == null ? '' : COMPASS[Math.round(((props.weather.windBearing % 360) / 45)) % 8],
)

const isToday = (iso: string) => new Date(iso).toDateString() === new Date().toDateString()
</script>

<template>
  <section class="weather" :class="{ 'weather--compact': compact }" :aria-label="`${weather.location}: ${conditionText(weather.condition)}, ${temp(weather.temperature, 1)}`">
    <div class="weather__now">
      <WeatherIcon :condition="weather.condition" :size="compact ? 40 : 56" :label="conditionText(weather.condition)" />
      <div>
        <div class="weather__location">{{ weather.location }}</div>
        <div class="weather__temp" data-testid="weather-temp">{{ temp(weather.temperature, 1) }}<span class="weather__unit">{{ unit.replace('°', '') }}</span></div>
        <div class="weather__condition">{{ conditionText(weather.condition) }}</div>
      </div>
      <dl v-if="!compact" class="weather__details">
        <template v-if="weather.apparentTemperature != null">
          <dt>{{ t.feelsLike }}</dt>
          <dd>{{ temp(weather.apparentTemperature, 1) }}</dd>
        </template>
        <template v-if="weather.humidity != null">
          <dt>{{ t.humidity }}</dt>
          <dd>{{ Math.round(weather.humidity) }}&nbsp;%</dd>
        </template>
        <template v-if="weather.windSpeed != null">
          <dt>{{ t.wind }}</dt>
          <dd>
            {{ formatNumber(weather.windSpeed, 0, locale) }}&nbsp;{{ weather.windSpeedUnit ?? 'km/h' }} {{ compass }}
          </dd>
        </template>
        <template v-if="weather.pressure != null">
          <dt>{{ t.pressure }}</dt>
          <dd>{{ formatNumber(weather.pressure, 0, locale) }}&nbsp;hPa</dd>
        </template>
        <template v-if="weather.uvIndex != null">
          <dt>{{ t.uv }}</dt>
          <dd>{{ formatNumber(weather.uvIndex, 0, locale) }}</dd>
        </template>
      </dl>
    </div>

    <div v-if="hourly.length" class="weather__hourly" role="list" :aria-label="t.hourly">
      <div v-for="h in hourly" :key="h.datetime" class="weather__hour" role="listitem">
        <span class="weather__muted">{{ hourFmt.format(new Date(h.datetime)) }}</span>
        <WeatherIcon :condition="h.condition" :size="28" :label="conditionText(h.condition)" />
        <strong>{{ temp(h.temperature) }}</strong>
        <span v-if="h.precipitationProbability" class="weather__rain">{{ Math.round(h.precipitationProbability) }}%</span>
      </div>
    </div>

    <ul v-if="!compact && daily.length" class="weather__daily" :aria-label="t.daily">
      <li v-for="d in daily" :key="d.datetime" class="weather__day">
        <span class="weather__dayname">{{ isToday(d.datetime) ? t.today : dayFmt.format(new Date(d.datetime)) }}</span>
        <WeatherIcon :condition="d.condition" :size="26" :label="conditionText(d.condition)" />
        <span class="weather__rain weather__rain--fixed">{{ d.precipitationProbability ? `${Math.round(d.precipitationProbability)}%` : '' }}</span>
        <span class="weather__muted weather__lo">{{ temp(d.templow) }}</span>
        <span class="weather__range"><span :style="bar(d.templow, d.temperature)" /></span>
        <strong class="weather__hi">{{ temp(d.temperature) }}</strong>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.weather {
  display: flex;
  flex-direction: column;
  gap: 16px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.weather__now {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 16px;
}
.weather__location {
  font-size: 0.8125rem;
  opacity: 0.6;
}
.weather__temp {
  font-size: 2rem;
  font-weight: 400;
  line-height: 1.1;
  font-variant-numeric: tabular-nums;
}
.weather--compact .weather__temp {
  font-size: 1.5rem;
}
.weather__unit {
  font-size: 1rem;
  vertical-align: top;
  opacity: 0.7;
}
.weather__condition {
  font-size: 0.95rem;
}
.weather__details {
  margin-left: auto;
  display: grid;
  grid-template-columns: auto auto;
  gap: 2px 16px;
  font-size: 0.8125rem;
}
.weather__details dt {
  opacity: 0.65;
}
.weather__details dd {
  margin: 0;
  text-align: right;
  font-variant-numeric: tabular-nums;
}
.weather__hourly {
  display: flex;
  gap: 4px;
  overflow-x: auto;
  padding-bottom: 4px;
  scrollbar-width: thin;
}
.weather__hour {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  min-width: 48px;
  padding: 4px 0;
  font-size: 0.8rem;
}
.weather__muted {
  opacity: 0.65;
}
.weather__rain {
  color: rgb(var(--v-theme-info, 33, 150, 243));
  font-size: 0.72rem;
}
.weather__rain--fixed {
  width: 32px;
  text-align: right;
}
.weather__daily {
  list-style: none;
  margin: 0;
  padding: 0;
}
.weather__day {
  display: grid;
  grid-template-columns: 56px 30px 36px 36px 1fr 36px;
  align-items: center;
  gap: 8px;
  padding: 3px 0;
  border-top: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.06);
  font-size: 0.85rem;
  font-variant-numeric: tabular-nums;
}
.weather__dayname {
  text-transform: capitalize;
}
.weather__lo {
  text-align: right;
}
.weather__range {
  position: relative;
  height: 4px;
  border-radius: 2px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.08);
}
.weather__range > span {
  position: absolute;
  top: 0;
  bottom: 0;
  border-radius: 2px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.45);
}
</style>
