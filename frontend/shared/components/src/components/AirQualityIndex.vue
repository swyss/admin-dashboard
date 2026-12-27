<script setup lang="ts">
import { computed } from 'vue'
import type { PollutantValue } from '../types'
import { AQI_BANDS, aqiBand } from '../utils/environment'
import { formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    /** European Air Quality Index (EEA), 0..100+ */
    index: number | null
    pollutants?: readonly PollutantValue[]
    locale?: string
    /** Six band names from good to extremely poor */
    bandLabels?: readonly string[]
    title?: string
  }>(),
  {
    pollutants: () => [],
    locale: undefined,
    bandLabels: () => ['Good', 'Fair', 'Moderate', 'Poor', 'Very poor', 'Extremely poor'],
    title: 'European AQI',
  },
)

const BANDS = AQI_BANDS
const band = computed(() => (props.index === null ? -1 : aqiBand(props.index)))
const markerLeft = computed(() => (props.index === null ? 0 : (Math.min(props.index, 120) / 120) * 100))
</script>

<template>
  <section class="aqi" :aria-label="`${title}: ${index ?? '–'} ${band >= 0 ? bandLabels[band] : ''}`.trim()">
    <div class="aqi__head">
      <span class="aqi__title">{{ title }}</span>
      <span class="aqi__value" data-testid="aqi-value">{{ index === null ? '–' : formatNumber(index, 0, locale) }}</span>
      <span v-if="band >= 0" class="aqi__band" data-testid="aqi-band">
        <span class="aqi__dot" :style="{ background: BANDS[band]!.color }" />{{ bandLabels[band] }}
      </span>
    </div>
    <div class="aqi__scale" aria-hidden="true">
      <span v-for="(b, i) in BANDS" :key="i" :style="{ background: b.color, flex: 1 }" />
      <span v-if="index !== null" class="aqi__marker" :style="{ left: `${markerLeft}%` }" />
    </div>
    <ul v-if="pollutants.length" class="aqi__list" role="list">
      <li v-for="p in pollutants" :key="p.key" class="aqi__row">
        <span>{{ p.label }}</span>
        <span class="aqi__bar">
          <span
            v-if="p.index !== null"
            :style="{ width: `${Math.min(100, p.index)}%`, background: BANDS[aqiBand(p.index)]!.color }"
          />
        </span>
        <span class="aqi__num">
          {{ p.value === null || p.value === undefined ? '–' : formatNumber(p.value, 1, locale) }}
          <small>{{ p.unit ?? 'µg/m³' }}</small>
        </span>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.aqi {
  min-width: 260px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-variant-numeric: tabular-nums;
}
.aqi__head {
  display: flex;
  align-items: baseline;
  gap: 12px;
  flex-wrap: wrap;
}
.aqi__title {
  font-size: 0.8125rem;
  opacity: 0.65;
}
.aqi__value {
  font-size: 2rem;
  font-weight: 600;
}
.aqi__band {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.aqi__dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
}
.aqi__scale {
  position: relative;
  display: flex;
  height: 8px;
  margin: 8px 0 12px;
  overflow: visible;
  border-radius: 2px;
}
.aqi__scale > span:not(.aqi__marker) {
  height: 100%;
}
.aqi__marker {
  position: absolute;
  top: -3px;
  width: 3px;
  height: 14px;
  margin-left: -1px;
  background: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.aqi__list {
  margin: 0;
  padding: 0;
  list-style: none;
}
.aqi__row {
  display: grid;
  grid-template-columns: 56px 1fr 96px;
  align-items: center;
  gap: 8px;
  padding: 3px 0;
  font-size: 0.8125rem;
}
.aqi__bar {
  height: 6px;
  border-radius: 3px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.08);
  overflow: hidden;
}
.aqi__bar > span {
  display: block;
  height: 100%;
}
.aqi__num {
  text-align: right;
}
.aqi__num small {
  opacity: 0.6;
}
</style>
