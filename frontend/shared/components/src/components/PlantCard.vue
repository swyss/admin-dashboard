<script setup lang="ts">
import { computed } from 'vue'
import type { PlantHealthState, PlantInfo } from '../types'
import { clamp } from '../utils/math'

const props = withDefaults(
  defineProps<{
    plant: PlantInfo
    readonly?: boolean
    busy?: boolean
    labels?: Partial<
      Record<PlantHealthState, string> & {
        water: string
        fertilize: string
        edit: string
        moisture: string
        nextWatering: string
        inDays: string
        dueToday: string
        overdue: string
        noSensor: string
        light: string
        lightLevels: string
        temperature: string
      }
    >
  }>(),
  { readonly: false, busy: false, labels: () => ({}) },
)

const emit = defineEmits<{ water: []; fertilize: []; edit: [] }>()

const t = computed(() => ({
  ok: 'Healthy',
  thirsty: 'Thirsty',
  overwatered: 'Too wet',
  needs_fertilizer: 'Needs fertilizer',
  unknown: 'Unknown',
  water: 'Water',
  fertilize: 'Fertilize',
  edit: 'Edit',
  moisture: 'Moisture',
  nextWatering: 'Next watering',
  inDays: 'in {n} d',
  dueToday: 'today',
  overdue: '{n} d overdue',
  noSensor: 'no sensor',
  light: 'Light',
  lightLevels: 'low,medium,bright,direct',
  temperature: 'Temperature',
  ...props.labels,
}))

const HEALTH_COLOR: Record<PlantHealthState, string> = {
  ok: 'success',
  thirsty: 'warning',
  overwatered: 'info',
  needs_fertilizer: 'secondary',
  unknown: 'grey',
}
const healthColor = computed(() => HEALTH_COLOR[props.plant.health])

// -----------------------------------------------------------------------------
// Moisture (sensor) with target band
// -----------------------------------------------------------------------------
const moisture = computed(() => props.plant.sensor?.moisture ?? null)
const band = computed(() => ({
  left: `${clamp(props.plant.moistureMin, 0, 100)}%`,
  width: `${clamp(props.plant.moistureMax - props.plant.moistureMin, 0, 100)}%`,
}))
const moistureColor = computed(() => {
  const m = moisture.value
  if (m === null) return 'grey'
  if (m < props.plant.moistureMin) return 'warning'
  if (m > props.plant.moistureMax) return 'info'
  return 'success'
})

// -----------------------------------------------------------------------------
// Watering schedule
// -----------------------------------------------------------------------------
const days = computed(() => props.plant.daysUntilWatering ?? null)
const scheduleText = computed(() => {
  if (days.value === null) return '–'
  if (days.value === 0) return t.value.dueToday
  if (days.value < 0) return t.value.overdue.replace('{n}', String(-days.value))
  return t.value.inDays.replace('{n}', String(days.value))
})
// Progress of the current watering cycle (1 = due)
const cycle = computed(() =>
  days.value === null ? 0 : clamp(1 - days.value / props.plant.wateringIntervalDays, 0, 1) * 100,
)

const LIGHT_ORDER = ['low', 'medium', 'bright', 'direct'] as const
const lightLevel = computed(() => LIGHT_ORDER.indexOf(props.plant.light ?? 'medium') + 1)
const lightText = computed(() => t.value.lightLevels.split(',')[lightLevel.value - 1] ?? props.plant.light)
</script>

<template>
  <v-card class="plant h-100 d-flex flex-column" border flat :loading="busy" :aria-label="`${plant.name}: ${t[plant.health]}`">
    <div class="plant__head">
      <div class="plant__info">
        <div class="plant__name">{{ plant.name }}</div>
        <div class="plant__meta">
          <span v-if="plant.species" class="plant__species">{{ plant.species }}</span>
          <span v-if="plant.location">{{ plant.location }}</span>
        </div>
      </div>
      <span class="plant__health" :class="`text-${healthColor}`" data-testid="plant-health">{{ t[plant.health] }}</span>
    </div>

    <v-card-text class="pt-0">
      <div class="plant__row">
        <span class="plant__key">{{ t.moisture }}</span>
        <span class="plant__value">{{ moisture === null ? t.noSensor : `${Math.round(moisture)} %` }}</span>
      </div>
      <div
        class="plant__bar"
        role="meter"
        :aria-label="t.moisture"
        aria-valuemin="0"
        aria-valuemax="100"
        :aria-valuenow="moisture ?? undefined"
      >
        <span class="plant__band" :style="band" />
        <span v-if="moisture !== null" class="plant__fill" :class="`bg-${moistureColor}`" :style="{ width: `${clamp(moisture, 0, 100)}%` }" />
      </div>

      <div class="plant__row">
        <span class="plant__key">{{ t.nextWatering }}</span>
        <span class="plant__value" :class="{ 'text-error': (days ?? 1) < 0, 'text-warning': days === 0 }">{{ scheduleText }}</span>
      </div>
      <div class="plant__bar">
        <span class="plant__fill" :class="(days ?? 1) <= 0 ? 'bg-warning' : 'bg-primary'" :style="{ width: `${cycle}%` }" />
      </div>

      <div class="plant__row">
        <span class="plant__key">{{ t.light }}</span>
        <span class="plant__value">{{ lightText }}</span>
      </div>
      <div v-if="plant.sensor?.temperature != null" class="plant__row">
        <span class="plant__key">{{ t.temperature }}</span>
        <span class="plant__value">{{ plant.sensor.temperature.toFixed(1) }}&nbsp;°C</span>
      </div>
    </v-card-text>

    <v-spacer />
    <v-card-actions v-if="!readonly" class="plant__actions">
      <v-btn variant="tonal" color="primary" size="small" :disabled="busy" data-testid="plant-water" @click="emit('water')">
        {{ t.water }}
      </v-btn>
      <v-btn variant="text" size="small" :disabled="busy" @click="emit('fertilize')">{{ t.fertilize }}</v-btn>
      <v-spacer />
      <v-btn variant="text" size="small" :disabled="busy" @click="emit('edit')">{{ t.edit }}</v-btn>
    </v-card-actions>
  </v-card>
</template>

<style scoped>
.plant__head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  padding: 12px 16px 8px;
}
.plant__info {
  min-width: 0;
}
.plant__name {
  font-weight: 600;
}
.plant__meta {
  display: flex;
  flex-wrap: wrap;
  gap: 0 8px;
  font-size: 0.8125rem;
  opacity: 0.6;
}
.plant__species {
  font-style: italic;
}
.plant__health {
  flex-shrink: 0;
  font-size: 0.8125rem;
  font-weight: 600;
}
.plant__row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-top: 8px;
  font-size: 0.8125rem;
}
.plant__key {
  opacity: 0.65;
}
.plant__value {
  font-weight: 500;
  font-variant-numeric: tabular-nums;
}
.plant__bar {
  position: relative;
  height: 4px;
  margin-top: 4px;
  border-radius: 2px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.08);
  overflow: hidden;
}
.plant__band {
  position: absolute;
  top: 0;
  bottom: 0;
  background: rgba(var(--v-theme-success, 76, 175, 80), 0.25);
}
.plant__fill {
  position: absolute;
  top: 0;
  bottom: 0;
  left: 0;
  transition: width 0.4s ease;
}
.plant__actions {
  border-top: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
</style>
