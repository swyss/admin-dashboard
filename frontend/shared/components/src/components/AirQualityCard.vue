<script setup lang="ts">
import { computed } from 'vue'
import { formatNumber } from '../utils/math'

type Rating = 'good' | 'moderate' | 'poor'

const props = withDefaults(
  defineProps<{
    room?: string
    /** CO2 in ppm */
    co2?: number | null
    /** Relative humidity in % */
    humidity?: number | null
    /** Temperature in °C */
    temperature?: number | null
    /** Fine dust PM2.5 in µg/m³ */
    pm25?: number | null
    locale?: string
    labels?: Partial<
      Record<Rating, string> & {
        co2: string
        humidity: string
        temperature: string
        pm25: string
        ventilate: string
        tooDry: string
        tooHumid: string
      }
    >
  }>(),
  { room: '', co2: null, humidity: null, temperature: null, pm25: null, locale: undefined, labels: () => ({}) },
)

const t = computed(() => ({
  good: 'Good',
  moderate: 'Moderate',
  poor: 'Poor',
  co2: 'CO₂',
  humidity: 'Humidity',
  temperature: 'Temperature',
  pm25: 'PM2.5',
  ventilate: 'Ventilate the room',
  tooDry: 'Air is too dry',
  tooHumid: 'Air is too humid',
  ...props.labels,
}))

/** Indoor guide values: CO2 per German Environment Agency (UBA), PM2.5 per WHO 2021 (24 h). */
function rateCo2(v: number): Rating {
  return v < 1000 ? 'good' : v <= 2000 ? 'moderate' : 'poor'
}
function rateHumidity(v: number): Rating {
  if (v >= 40 && v <= 60) return 'good'
  return v >= 30 && v <= 70 ? 'moderate' : 'poor'
}
function rateTemperature(v: number): Rating {
  if (v >= 19 && v <= 24) return 'good'
  return v >= 17 && v <= 26 ? 'moderate' : 'poor'
}
function ratePm25(v: number): Rating {
  return v <= 15 ? 'good' : v <= 35 ? 'moderate' : 'poor'
}

const metrics = computed(() =>
  [
    { key: 'co2', label: t.value.co2, value: props.co2, unit: 'ppm', decimals: 0, rate: rateCo2 },
    { key: 'humidity', label: t.value.humidity, value: props.humidity, unit: '%', decimals: 0, rate: rateHumidity },
    { key: 'temperature', label: t.value.temperature, value: props.temperature, unit: '°C', decimals: 1, rate: rateTemperature },
    { key: 'pm25', label: t.value.pm25, value: props.pm25, unit: 'µg/m³', decimals: 0, rate: ratePm25 },
  ]
    .filter((m): m is typeof m & { value: number } => m.value !== null && Number.isFinite(m.value))
    .map((m) => ({ ...m, rating: m.rate(m.value) })),
)

const ORDER: Rating[] = ['good', 'moderate', 'poor']
const overall = computed<Rating | null>(() =>
  metrics.value.length ? ORDER[Math.max(...metrics.value.map((m) => ORDER.indexOf(m.rating)))]! : null,
)
const hints = computed(() => {
  const list: string[] = []
  if (props.co2 !== null && rateCo2(props.co2) !== 'good') list.push(t.value.ventilate)
  if (props.humidity !== null && props.humidity < 40) list.push(t.value.tooDry)
  if (props.humidity !== null && props.humidity > 60) list.push(t.value.tooHumid)
  return list
})
</script>

<template>
  <section class="air" :aria-label="`${room} ${overall ? t[overall] : ''}`.trim()">
    <div class="air__head">
      <span class="air__room">{{ room }}</span>
      <span v-if="overall" class="air__overall" :class="`air--${overall}`" data-testid="air-overall">{{ t[overall] }}</span>
    </div>
    <ul class="air__list">
      <li v-for="m in metrics" :key="m.key" class="air__row">
        <span class="air__dot" :class="`air--${m.rating}`" :aria-label="t[m.rating]" />
        <span class="air__label">{{ m.label }}</span>
        <span class="air__value">{{ formatNumber(m.value, m.decimals, locale) }} <small>{{ m.unit }}</small></span>
      </li>
    </ul>
    <p v-for="hint in hints" :key="hint" class="air__hint">{{ hint }}</p>
  </section>
</template>

<style scoped>
.air {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 220px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.air__head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
}
.air__room {
  font-weight: 600;
}
.air__overall {
  font-size: 0.8125rem;
  font-weight: 600;
}
.air__list {
  list-style: none;
  margin: 0;
  padding: 0;
}
.air__row {
  display: grid;
  grid-template-columns: 10px 1fr auto;
  align-items: center;
  gap: 8px;
  padding: 5px 0;
  border-bottom: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
  font-size: 0.875rem;
}
.air__dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: currentColor;
}
.air__label {
  opacity: 0.7;
}
.air__value {
  font-weight: 500;
  font-variant-numeric: tabular-nums;
}
.air__value small {
  opacity: 0.6;
}
.air--good {
  color: rgb(var(--v-theme-success, 76, 175, 80));
}
.air--moderate {
  color: rgb(var(--v-theme-warning, 251, 140, 0));
}
.air--poor {
  color: rgb(var(--v-theme-error, 176, 0, 32));
}
.air__hint {
  margin: 2px 0 0;
  font-size: 0.8125rem;
  opacity: 0.75;
}
</style>
