<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    name: string
    devices?: number
    lightsOn?: number
    lightsTotal?: number
    temperature?: number | null
    humidity?: number | null
    /** Average brightness of the lights that are on (0..100) */
    brightness?: number | null
    alerts?: number
    editable?: boolean
    icon?: string
    locale?: string
    labels?: Partial<Record<'devices' | 'lightsOn' | 'allOn' | 'allOff' | 'brightness' | 'alerts', string>>
  }>(),
  {
    devices: 0,
    lightsOn: 0,
    lightsTotal: 0,
    temperature: null,
    humidity: null,
    brightness: null,
    alerts: 0,
    editable: false,
    icon: 'mdi-sofa-outline',
    locale: undefined,
    labels: () => ({}),
  },
)
const emit = defineEmits<{ toggle: [on: boolean]; brightness: [value: number]; open: [] }>()

const t = computed(() => ({
  devices: 'devices',
  lightsOn: 'lights on',
  allOn: 'All on',
  allOff: 'All off',
  brightness: 'Brightness',
  alerts: 'alerts',
  ...props.labels,
}))
const anyOn = computed(() => props.lightsOn > 0)
const level = ref(props.brightness ?? 0)
watch(
  () => props.brightness,
  (v) => (level.value = v ?? 0),
)
</script>

<template>
  <article class="room" :class="{ 'room--lit': anyOn }" :data-testid="`room-${name}`">
    <button type="button" class="room__head" @click="emit('open')">
      <span class="room__icon mdi" :class="icon" aria-hidden="true" />
      <span class="room__title">
        <span class="room__name">{{ name }}</span>
        <span class="room__meta">
          {{ devices }} {{ t.devices }}
          <template v-if="lightsTotal"> · {{ lightsOn }}/{{ lightsTotal }} {{ t.lightsOn }}</template>
          <template v-if="alerts"> · <b class="room__alert">{{ alerts }} {{ t.alerts }}</b></template>
        </span>
      </span>
      <span v-if="temperature != null" class="room__climate">
        <span class="room__temp">{{ formatNumber(temperature, 1, locale) }}°</span>
        <span v-if="humidity != null" class="room__hum">{{ formatNumber(humidity, 0, locale) }} %</span>
      </span>
    </button>
    <div v-if="editable && lightsTotal" class="room__controls">
      <input
        v-model.number="level"
        type="range"
        min="0"
        max="100"
        step="5"
        class="room__range"
        :aria-label="`${t.brightness} ${name}`"
        :data-testid="`room-brightness-${name}`"
        @change="emit('brightness', level)"
      />
      <button type="button" class="room__btn" :class="{ 'room__btn--on': anyOn }" :data-testid="`room-toggle-${name}`" @click="emit('toggle', !anyOn)">
        {{ anyOn ? t.allOff : t.allOn }}
      </button>
    </div>
  </article>
</template>

<style scoped>
.room {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px;
  border-radius: 12px;
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.12);
  background: rgb(var(--v-theme-surface, 255, 255, 255));
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.room--lit {
  background: linear-gradient(135deg, rgba(255, 210, 122, 0.22), rgb(var(--v-theme-surface, 255, 255, 255)) 60%);
}
.room__head {
  display: flex;
  align-items: center;
  gap: 10px;
  border: none;
  background: transparent;
  color: inherit;
  font: inherit;
  text-align: left;
  padding: 0;
  cursor: pointer;
}
.room__head:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
  outline-offset: 2px;
}
.room__icon {
  font-size: 26px;
  opacity: 0.8;
}
.room__title {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-width: 0;
}
.room__name {
  font-weight: 600;
  font-size: 1rem;
}
.room__meta {
  font-size: 0.75rem;
  opacity: 0.75;
}
.room__alert {
  color: rgb(var(--v-theme-warning, 251, 140, 0));
}
.room__climate {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  font-variant-numeric: tabular-nums;
}
.room__temp {
  font-size: 1.25rem;
  font-weight: 300;
}
.room__hum {
  font-size: 0.75rem;
  opacity: 0.7;
}
.room__controls {
  display: flex;
  align-items: center;
  gap: 8px;
}
.room__range {
  flex: 1;
}
.room__btn {
  padding: 4px 10px;
  border-radius: 999px;
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.25);
  background: transparent;
  color: inherit;
  font: inherit;
  font-size: 0.75rem;
  white-space: nowrap;
  cursor: pointer;
}
.room__btn--on {
  background: rgb(var(--v-theme-primary, 25, 118, 210));
  border-color: rgb(var(--v-theme-primary, 25, 118, 210));
  color: rgb(var(--v-theme-on-primary, 255, 255, 255));
}
</style>
