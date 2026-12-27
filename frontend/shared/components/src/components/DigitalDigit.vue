<script setup lang="ts">
import { computed } from 'vue'
import { resolveColor } from '../utils/color'
import { encodeDisplay, formatForDisplay, type Segment } from '../utils/seven-segment'

const props = withDefaults(
  defineProps<{
    value: number | string
    digits?: number
    decimals?: number
    color?: string
    background?: string
    height?: number
    showInactive?: boolean
    label?: string
    unit?: string
  }>(),
  {
    digits: 6,
    decimals: 0,
    color: 'on-surface',
    background: 'transparent',
    height: 56,
    showInactive: false,
    label: '',
    unit: '',
  },
)

// Segment polygons in a 60x100 cell.
const SEGMENTS: Record<Segment, string> = {
  a: '12,4 48,4 42,10 18,10',
  b: '50,6 50,46 44,42 44,12',
  c: '50,54 50,94 44,88 44,58',
  d: '12,96 48,96 42,90 18,90',
  e: '10,54 16,58 16,88 10,94',
  f: '10,6 16,12 16,42 10,46',
  g: '12,50 18,45 42,45 48,50 42,55 18,55',
}
const SEGMENT_KEYS = Object.keys(SEGMENTS) as Segment[]

const text = computed(() => formatForDisplay(props.value, props.digits, props.decimals))
const cells = computed(() => encodeDisplay(text.value))
const fill = computed(() => resolveColor(props.color))
const width = computed(() => cells.value.length * 64 + 8)
</script>

<template>
  <div class="digital-digit" role="img" :aria-label="`${label} ${text.trim()} ${unit}`.trim()">
    <svg
      :viewBox="`0 0 ${width} 108`"
      :height="height"
      :width="(height * width) / 108"
      :style="{ background, borderRadius: '4px' }"
    >
      <g v-for="(cell, i) in cells" :key="i" :transform="`translate(${8 + i * 64}, 4)`">
        <polygon
          v-for="seg in SEGMENT_KEYS"
          :key="seg"
          :points="SEGMENTS[seg]"
          :fill="fill"
          :opacity="cell.segments.has(seg) ? 1 : showInactive ? 0.1 : 0"
        />
        <circle cx="56" cy="94" r="4" :fill="fill" :opacity="cell.dot ? 1 : showInactive ? 0.1 : 0" />
      </g>
    </svg>
    <span v-if="unit" class="digital-digit__unit">{{ unit }}</span>
  </div>
</template>

<style scoped>
.digital-digit {
  display: inline-flex;
  align-items: flex-end;
  gap: 6px;
}
.digital-digit__unit {
  font-size: 0.875rem;
  opacity: 0.6;
}
</style>
