<script setup lang="ts">
import { computed } from 'vue'
import { COLOR_SCALES, interpolateColor, type ColorScaleName } from '../utils/color'
import { formatNumber, toFraction } from '../utils/math'

const props = withDefaults(
  defineProps<{
    data: number[][]
    min?: number | null
    max?: number | null
    colorScale?: ColorScaleName
    rowLabels?: string[]
    columnLabels?: string[]
    showValues?: boolean
    decimals?: number
    unit?: string
    cellSize?: number
    gap?: number
    label?: string
  }>(),
  {
    min: null,
    max: null,
    colorScale: 'viridis',
    rowLabels: () => [],
    columnLabels: () => [],
    showValues: false,
    decimals: 2,
    unit: '',
    cellSize: 32,
    gap: 2,
    label: 'Heatmap',
  },
)

const emit = defineEmits<{ cellClick: [{ row: number; column: number; value: number }] }>()

const flat = computed(() => props.data.flat().filter(Number.isFinite))
const lo = computed(() => props.min ?? (flat.value.length ? Math.min(...flat.value) : 0))
const hi = computed(() => props.max ?? (flat.value.length ? Math.max(...flat.value) : 1))
const stops = computed(() => COLOR_SCALES[props.colorScale])

const columns = computed(() => Math.max(0, ...props.data.map((r) => r.length)))
const colorOf = (v: number) => interpolateColor(stops.value, toFraction(v, lo.value, hi.value))
// Pick readable text color based on scale position (dark ends for viridis/blue-red)
const textColorOf = (v: number) => {
  const t = toFraction(v, lo.value, hi.value)
  return props.colorScale === 'viridis' ? (t < 0.55 ? '#fff' : '#111') : t < 0.2 || t > 0.8 ? '#fff' : '#111'
}

const legendGradient = computed(
  () => `linear-gradient(90deg, ${stops.value.map(([o, c]) => `rgb(${c.join(',')}) ${o * 100}%`).join(', ')})`,
)

const gridStyle = computed(() => ({
  gridTemplateColumns: `${props.rowLabels.length ? 'auto ' : ''}repeat(${columns.value}, ${props.cellSize}px)`,
  gap: `${props.gap}px`,
}))
</script>

<template>
  <figure class="heatmap">
    <div class="heatmap__grid" role="grid" :aria-label="label" :style="gridStyle">
      <template v-if="columnLabels.length">
        <span v-if="rowLabels.length" />
        <span v-for="(c, ci) in columnLabels" :key="`c-${ci}`" class="heatmap__col-label">{{ c }}</span>
      </template>
      <template v-for="(row, ri) in data" :key="`r-${ri}`">
        <span v-if="rowLabels.length" class="heatmap__row-label">{{ rowLabels[ri] }}</span>
        <button
          v-for="(v, ci) in row"
          :key="`${ri}-${ci}`"
          type="button"
          role="gridcell"
          class="heatmap__cell"
          :style="{ width: `${cellSize}px`, height: `${cellSize}px`, background: colorOf(v), color: textColorOf(v) }"
          :title="`${rowLabels[ri] ?? ri + 1} / ${columnLabels[ci] ?? ci + 1}: ${formatNumber(v, decimals)} ${unit}`"
          :aria-label="`${rowLabels[ri] ?? `Row ${ri + 1}`}, ${columnLabels[ci] ?? `Column ${ci + 1}`}: ${formatNumber(v, decimals)} ${unit}`"
          @click="emit('cellClick', { row: ri, column: ci, value: v })"
        >
          <span v-if="showValues" class="heatmap__value">{{ formatNumber(v, decimals) }}</span>
        </button>
      </template>
    </div>
    <figcaption class="heatmap__legend">
      <span>{{ formatNumber(lo, decimals) }} {{ unit }}</span>
      <span class="heatmap__legend-bar" :style="{ background: legendGradient }" />
      <span>{{ formatNumber(hi, decimals) }} {{ unit }}</span>
    </figcaption>
  </figure>
</template>

<style scoped>
.heatmap {
  margin: 0;
  display: inline-flex;
  flex-direction: column;
  gap: 8px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  max-width: 100%;
  overflow-x: auto;
}
.heatmap__grid {
  display: grid;
  align-items: center;
}
.heatmap__col-label,
.heatmap__row-label {
  font-size: 10px;
  opacity: 0.65;
  text-align: center;
  padding: 0 4px;
}
.heatmap__cell {
  border: none;
  border-radius: 3px;
  padding: 0;
  cursor: pointer;
  transition:
    transform 0.1s,
    background 0.4s;
  display: grid;
  place-items: center;
}
.heatmap__cell:hover,
.heatmap__cell:focus-visible {
  transform: scale(1.12);
  outline: 2px solid rgb(var(--v-theme-on-surface, 0, 0, 0));
  z-index: 1;
}
.heatmap__value {
  font-size: 9px;
  font-variant-numeric: tabular-nums;
}
.heatmap__legend {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 11px;
}
.heatmap__legend-bar {
  flex: 1;
  max-width: 200px;
  height: 8px;
  border-radius: 4px;
}
</style>
