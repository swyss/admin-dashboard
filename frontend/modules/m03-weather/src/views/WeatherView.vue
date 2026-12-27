<script setup lang="ts">
import {
  AirQualityIndex,
  Barometer,
  DailyForecast,
  ForecastComparison,
  FreshnessIndicator,
  HourlyForecast,
  LocationSearch,
  PollenForecast,
  PrecipitationChart,
  PropertyList,
  SourceStatusList,
  SunTimes,
  TemperatureChart,
  UvIndexMeter,
  WeatherNow,
  WeatherWarnings,
  WindCompass,
  type LocationResult,
  type PollutantValue,
  type PropertyItem,
} from '@app/components'
import { usePolling } from '@app/core'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import messages from '../locales'
import { useWeatherStore } from '../store'

const { t, tm, locale } = useI18n()
const store = useWeatherStore()
const intlLocale = computed(() => (locale.value === 'de' ? 'de-CH' : 'en'))
type Labels = (typeof messages.de)['labels']
const L = computed(() => tm('weather.labels') as unknown as Labels)
const conditions = computed(() => tm('weather.conditions') as Record<string, string>)
const metric = ref<'temperature' | 'precipitation' | 'windSpeed'>('temperature')

// Provider data refreshes every 10 minutes (the backend caches upstream calls)
const { refresh } = usePolling(() => store.load(), 10 * 60_000)

const report = computed(() => store.report)
const tz = computed(() => report.value?.timezone)
const current = computed(() => report.value?.current ?? null)
const today = computed(() => report.value?.daily[0] ?? null)
const air = computed(() => report.value?.airQuality ?? null)
const sourceName = (id: string) => report.value?.sources.find((s) => s.id === id)?.name ?? id

const nowData = computed(() => {
  const c = current.value
  return {
    condition: c?.condition ?? null,
    temperature: c?.temperature ?? null,
    apparentTemperature: c?.apparentTemperature,
    humidity: c?.humidity,
    dewPoint: c?.dewPoint,
    pressure: c?.pressureMsl,
    cloudCover: c?.cloudCover,
    visibility: c?.visibility,
    precipitation: c?.precipitation,
    windSpeed: c?.windSpeed,
    windGusts: c?.windGusts,
    windDirection: c?.windDirection,
    uvIndex: c?.uvIndex,
    isDay: c?.isDay,
  }
})
const hours = computed(() => report.value?.hourly ?? [])
const pressureChange = computed(() => {
  const h = hours.value
  const now = h[0]?.pressureMsl
  const later = h[3]?.pressureMsl
  return now !== null && now !== undefined && later !== null && later !== undefined ? later - now : null
})
const pollutants = computed<PollutantValue[]>(() => {
  const a = air.value?.current
  if (!a) return []
  return [
    { key: 'pm2_5', label: 'PM2.5', index: a.europeanAqiPm25 ?? null, value: a.pm25 },
    { key: 'pm10', label: 'PM10', index: a.europeanAqiPm10 ?? null, value: a.pm10 },
    { key: 'no2', label: 'NO₂', index: a.europeanAqiNo2 ?? null, value: a.no2 },
    { key: 'o3', label: 'O₃', index: a.europeanAqiO3 ?? null, value: a.o3 },
    { key: 'so2', label: 'SO₂', index: a.europeanAqiSo2 ?? null, value: a.so2 },
  ]
})
const pollenDays = computed(() => (air.value?.pollenDaily ?? []).slice(0, 4))
const warnings = computed(() =>
  (report.value?.warnings ?? []).map((w) => ({ ...w, source: sourceName(w.source) })),
)
const station = computed<PropertyItem[]>(() => {
  const s = report.value?.station
  if (!s) return []
  return [
    { label: s.stationName, value: s.stationId ?? '', mono: true },
    { label: L.value.distance, value: s.distanceM !== null && s.distanceM !== undefined ? Math.round(s.distanceM / 100) / 10 : null, unit: 'km' },
    { label: L.value.temperatureLabel, value: s.temperature, unit: '°C' },
    { label: L.value.humidity, value: s.humidity, unit: '%' },
    { label: L.value.pressure, value: s.pressureMsl, unit: 'hPa' },
    { label: L.value.wind, value: s.windSpeed, unit: 'km/h' },
    { label: L.value.gusts, value: s.windGust, unit: 'km/h' },
    { label: L.value.precipitation60, value: s.precipitation60, unit: 'mm' },
    { label: L.value.sunshine60, value: s.sunshine60, unit: 'min' },
  ]
})
const generatedAt = computed(() => (report.value ? Date.parse(report.value.generatedAt) : null))

function onSelect(location: LocationResult): void {
  void store.select({ ...location, admin1: location.admin1 ?? null, countryCode: location.countryCode ?? null })
}
</script>

<template>
  <v-container fluid class="pa-4 pa-md-6">
    <div class="d-flex flex-wrap align-center ga-3 mb-4">
      <h1 class="text-headline-small">{{ t('weather.title') }}</h1>
      <v-chip v-if="report" size="small" variant="outlined" prepend-icon="mdi-map-marker" data-testid="weather-location">
        {{ report.location.name }}
      </v-chip>
      <v-btn v-if="store.location" size="small" variant="text" prepend-icon="mdi-home-map-marker" @click="store.select(null)">
        {{ t('weather.defaultLocation') }}
      </v-btn>
      <v-spacer />
      <div style="min-width: 260px">
        <LocationSearch
          :search="store.search"
          :locale="intlLocale"
          :labels="{ placeholder: t('weather.search'), empty: t('weather.noResults'), error: t('weather.searchFailed') }"
          @select="onSelect"
        />
      </div>
      <FreshnessIndicator
        v-if="generatedAt"
        :timestamp="generatedAt"
        :stale-after="900"
        :offline-after="3600"
        :locale="intlLocale"
        :labels="{ live: L.ok, stale: L.stale, offline: L.unavailable, never: L.unavailable, updated: L.updated }"
      />
      <v-btn prepend-icon="mdi-refresh" variant="text" :loading="store.loading" @click="refresh()">{{ t('weather.reload') }}</v-btn>
    </div>

    <v-alert v-if="store.error" type="warning" variant="tonal" class="mb-4" :title="t('weather.error')" :text="store.error" />

    <template v-if="report">
      <v-alert v-if="!current" type="info" variant="tonal" class="mb-4" data-testid="weather-no-forecast" :text="t('weather.noForecast')" />
      <v-card v-if="warnings.length" border flat class="mb-4" data-testid="weather-warnings">
        <v-card-title>{{ t('weather.warnings') }}</v-card-title>
        <v-card-text>
          <WeatherWarnings
            :warnings="warnings"
            :locale="intlLocale"
            :time-zone="tz"
            :labels="{
              minor: L.minor,
              moderate: L.moderate,
              severe: L.severe,
              extreme: L.extreme,
              unknown: L.unknown,
              empty: L.noWarnings,
              from: L.from,
              until: L.until,
              details: L.details,
              source: L.source,
            }"
          />
        </v-card-text>
      </v-card>

      <v-row density="compact">
        <v-col cols="12" md="8">
          <v-card border flat class="h-100" data-testid="weather-now">
            <v-card-title>{{ t('weather.now') }}</v-card-title>
            <v-card-text>
              <WeatherNow
                v-if="current"
                :data="nowData"
                :location="report.location.name"
                :condition-labels="conditions"
                :locale="intlLocale"
                :labels="{
                  feelsLike: L.feelsLike,
                  humidity: L.humidity,
                  dewPoint: L.dewPoint,
                  pressure: L.pressure,
                  cloudCover: L.cloudCover,
                  visibility: L.visibility,
                  precipitation: L.precipitation,
                  wind: L.wind,
                  gusts: L.gusts,
                  uv: L.uv,
                }"
              />
            </v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12" md="4">
          <v-card border flat class="h-100">
            <v-card-title>{{ t('weather.sun') }}</v-card-title>
            <v-card-text>
              <SunTimes
                :sunrise="today?.sunrise ?? null"
                :sunset="today?.sunset ?? null"
                :daylight-seconds="today?.daylightSeconds ?? null"
                :sunshine-seconds="today?.sunshineSeconds ?? null"
                :locale="intlLocale"
                :time-zone="tz"
                :moon-phases="L.moonPhases"
                :labels="{ sunrise: L.sunrise, sunset: L.sunset, daylight: L.daylight, sunshine: L.sunshine, moon: L.moon }"
              />
            </v-card-text>
          </v-card>
        </v-col>

        <v-col cols="12">
          <v-card border flat>
            <v-card-title>{{ t('weather.hourly') }}</v-card-title>
            <v-card-text><HourlyForecast :hours="hours" :locale="intlLocale" :time-zone="tz" /></v-card-text>
          </v-card>
        </v-col>

        <v-col cols="12" md="6">
          <v-card border flat>
            <v-card-title>{{ t('weather.temperature') }}</v-card-title>
            <v-card-text>
              <TemperatureChart
                :hours="hours"
                :locale="intlLocale"
                :time-zone="tz"
                :labels="{ temperature: t('weather.metrics.temperature'), apparent: L.apparent, title: t('weather.temperature') }"
              />
            </v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12" md="6">
          <v-card border flat>
            <v-card-title>{{ t('weather.precipitation') }}</v-card-title>
            <v-card-text>
              <PrecipitationChart
                :hours="hours"
                :locale="intlLocale"
                :time-zone="tz"
                :labels="{ amount: L.amount, probability: L.probability, title: t('weather.precipitation') }"
              />
            </v-card-text>
          </v-card>
        </v-col>

        <v-col cols="12" md="5">
          <v-card border flat class="h-100">
            <v-card-title>{{ t('weather.daily') }}</v-card-title>
            <v-card-text>
              <DailyForecast :days="report.daily" :locale="intlLocale" :today-label="L.today" />
            </v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12" md="7">
          <v-card border flat class="h-100" data-testid="weather-comparison">
            <v-card-title class="d-flex flex-wrap align-center ga-2">
              {{ t('weather.comparison') }}
              <v-spacer />
              <v-btn-toggle v-model="metric" density="compact" variant="outlined" mandatory divided>
                <v-btn value="temperature" size="small">{{ t('weather.metrics.temperature') }}</v-btn>
                <v-btn value="precipitation" size="small">{{ t('weather.metrics.precipitation') }}</v-btn>
                <v-btn value="windSpeed" size="small">{{ t('weather.metrics.windSpeed') }}</v-btn>
              </v-btn-toggle>
            </v-card-title>
            <v-card-text>
              <ForecastComparison
                :sources="report.comparison"
                :metric="metric"
                :locale="intlLocale"
                :time-zone="tz"
                :labels="{ title: t('weather.comparison'), spread: L.spread, single: L.single }"
              />
            </v-card-text>
          </v-card>
        </v-col>

        <v-col cols="12" md="4">
          <v-card border flat class="h-100" data-testid="weather-air">
            <v-card-title>{{ t('weather.airQuality') }}</v-card-title>
            <v-card-text>
              <AirQualityIndex
                :index="air?.current?.europeanAqi ?? null"
                :pollutants="pollutants"
                :band-labels="L.aqiBands"
                :locale="intlLocale"
              />
            </v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12" md="4">
          <v-card border flat class="h-100">
            <v-card-title>{{ t('weather.uvPressure') }}</v-card-title>
            <v-card-text class="d-flex flex-column ga-4">
              <UvIndexMeter
                :value="current?.uvIndex ?? air?.current?.uvIndex ?? null"
                :max="today?.uvIndexMax ?? null"
                :locale="intlLocale"
                :labels="{
                  title: L.uv,
                  low: L.uvLow,
                  moderate: L.uvModerate,
                  high: L.uvHigh,
                  veryHigh: L.uvVeryHigh,
                  extreme: L.uvExtreme,
                  dailyMax: L.uvMax,
                }"
              />
              <div class="text-center">
                <Barometer
                  :value="current?.pressureMsl ?? null"
                  :change="pressureChange"
                  :locale="intlLocale"
                  :labels="{ rising: L.rising, falling: L.falling, steady: L.steady, low: L.low, high: L.high }"
                />
                <div class="text-caption text-medium-emphasis">{{ t('weather.forecast3h') }}</div>
              </div>
            </v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12" md="4">
          <v-card border flat class="h-100">
            <v-card-title>{{ t('weather.wind') }}</v-card-title>
            <v-card-text class="text-center">
              <WindCompass
                :bearing="current?.windDirection ?? null"
                :speed="current?.windSpeed ?? null"
                :gust="current?.windGusts ?? null"
                :points="L.points"
                :gust-label="L.gusts"
                :locale="intlLocale"
                :size="180"
              />
            </v-card-text>
          </v-card>
        </v-col>

        <v-col cols="12" :md="station.length ? 8 : 12">
          <v-card border flat class="h-100" data-testid="weather-pollen">
            <v-card-title>{{ t('weather.pollen') }}</v-card-title>
            <v-card-text>
              <PollenForecast
                :days="pollenDays"
                :locale="intlLocale"
                :labels="{
                  alder: L.alder,
                  birch: L.birch,
                  grass: L.grass,
                  mugwort: L.mugwort,
                  olive: L.olive,
                  ragweed: L.ragweed,
                  none: L.none,
                  low: L.pollenLow,
                  moderate: L.pollenModerate,
                  high: L.pollenHigh,
                  veryHigh: L.pollenVeryHigh,
                  empty: L.pollenEmpty,
                  today: L.today,
                }"
              />
            </v-card-text>
          </v-card>
        </v-col>
        <v-col v-if="station.length" cols="12" md="4">
          <v-card border flat class="h-100">
            <v-card-title>{{ t('weather.station') }}</v-card-title>
            <v-card-text><PropertyList :items="station" :decimals="1" :locale="intlLocale" :labels="{ copy: L.copy, copied: L.copied }" /></v-card-text>
          </v-card>
        </v-col>

        <v-col cols="12">
          <v-card border flat data-testid="weather-sources">
            <v-card-title>{{ t('weather.sources') }}</v-card-title>
            <v-card-subtitle>{{ t('weather.sourcesHint') }}</v-card-subtitle>
            <v-card-text>
              <SourceStatusList
                :sources="report.sources"
                :locale="intlLocale"
                :labels="{ ok: L.ok, stale: L.stale, error: L.unavailable, updated: L.updated }"
              />
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>
    </template>
    <v-skeleton-loader v-else-if="store.loading" type="card, card" />
  </v-container>
</template>
