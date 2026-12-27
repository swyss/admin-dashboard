<script setup lang="ts">
import { computed } from 'vue'
import { UV_SEGMENTS, uvCategory } from '../utils/environment'
import { formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    value: number | null
    /** Daily maximum (optional second marker) */
    max?: number | null
    locale?: string
    labels?: Partial<{ title: string; low: string; moderate: string; high: string; veryHigh: string; extreme: string; dailyMax: string }>
  }>(),
  { max: null, locale: undefined, labels: () => ({}) },
)

const t = computed(() => ({
  title: 'UV index',
  low: 'Low',
  moderate: 'Moderate',
  high: 'High',
  veryHigh: 'Very high',
  extreme: 'Extreme',
  dailyMax: 'Max today',
  ...props.labels,
}))
const SEGMENTS = UV_SEGMENTS
const category = computed(() => (props.value === null ? null : uvCategory(props.value)))
const pos = (v: number) => `${(Math.min(Math.max(v, 0), 13) / 13) * 100}%`
</script>

<template>
  <section class="uv" :aria-label="`${t.title} ${value ?? '–'} ${category ? t[category] : ''}`.trim()">
    <div class="uv__head">
      <span class="uv__title">{{ t.title }}</span>
      <span class="uv__value">{{ value === null ? '–' : formatNumber(value, 1, locale) }}</span>
      <span v-if="category" class="uv__cat" data-testid="uv-category">{{ t[category] }}</span>
    </div>
    <div class="uv__scale" aria-hidden="true">
      <span
        v-for="s in SEGMENTS"
        :key="s.key"
        :style="{ left: pos(s.from), width: `calc(${pos(s.to)} - ${pos(s.from)})`, background: s.color }"
      />
      <span v-if="value !== null" class="uv__marker" :style="{ left: pos(value) }" />
      <span v-if="max !== null" class="uv__marker uv__marker--max" :style="{ left: pos(max) }" />
    </div>
    <div v-if="max !== null" class="uv__max">{{ t.dailyMax }}: {{ formatNumber(max, 1, locale) }}</div>
  </section>
</template>

<style scoped>
.uv {
  min-width: 220px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-variant-numeric: tabular-nums;
}
.uv__head {
  display: flex;
  align-items: baseline;
  gap: 10px;
}
.uv__title {
  font-size: 0.8125rem;
  opacity: 0.65;
}
.uv__value {
  font-size: 1.75rem;
  font-weight: 600;
}
.uv__scale {
  position: relative;
  height: 8px;
  margin: 8px 0 4px;
}
.uv__scale > span {
  position: absolute;
  top: 0;
  height: 100%;
}
.uv__marker {
  top: -3px !important;
  width: 3px;
  height: 14px !important;
  margin-left: -1px;
  background: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.uv__marker--max {
  opacity: 0.4;
}
.uv__max {
  font-size: 0.75rem;
  opacity: 0.65;
}
</style>
