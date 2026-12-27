<script setup lang="ts">
import { computed } from 'vue'
import type { Zone } from '../types'
import { resolveColor, zoneColor } from '../utils/color'
import { formatNumber, linearTicks, toFraction } from '../utils/math'

const props = withDefaults(
  defineProps<{
    value: number
    min?: number
    max?: number
    target?: number | null
    zones?: Zone[]
    unit?: string
    label?: string
    decimals?: number
    color?: string
    orientation?: 'horizontal' | 'vertical'
    length?: number
    thickness?: number
    ticks?: number
  }>(),
  {
    min: 0,
    max: 100,
    target: null,
    zones: () => [],
    unit: '',
    label: '',
    decimals: 1,
    color: 'primary',
    orientation: 'horizontal',
    length: 280,
    thickness: 18,
    ticks: 5,
  },
)

const vertical = computed(() => props.orientation === 'vertical')
const pos = (v: number) => toFraction(v, props.min, props.max) * 100
const fraction = computed(() => pos(props.value))
const barColor = computed(() => zoneColor(props.zones, props.value, props.color))
const zoneBands = computed(() =>
  props.zones.map((z) => ({ start: pos(z.from), size: pos(z.to) - pos(z.from), color: resolveColor(z.color) })),
)
const tickValues = computed(() => linearTicks(props.min, props.max, props.ticks))
const display = computed(() => `${formatNumber(props.value, props.decimals)} ${props.unit}`.trim())

// Axis style helpers: horizontal grows left→right, vertical bottom→top.
const along = (start: number, size: number) =>
  vertical.value ? { bottom: `${start}%`, height: `${size}%` } : { left: `${start}%`, width: `${size}%` }
const at = (p: number) => (vertical.value ? { bottom: `${p}%` } : { left: `${p}%` })
</script>

<template>
  <div
    class="linear-gauge"
    :class="vertical ? 'linear-gauge--vertical' : 'linear-gauge--horizontal'"
    role="meter"
    :aria-valuemin="min"
    :aria-valuemax="max"
    :aria-valuenow="value"
    :aria-valuetext="display"
    :aria-label="label || undefined"
  >
    <div v-if="label || unit" class="linear-gauge__header">
      <span class="linear-gauge__label">{{ label }}</span>
      <span class="linear-gauge__value">{{ display }}</span>
    </div>
    <div
      class="linear-gauge__track"
      :style="vertical ? { height: `${length}px`, width: `${thickness}px` } : { width: `${length}px`, height: `${thickness}px` }"
    >
      <div
        v-for="(z, i) in zoneBands"
        :key="i"
        class="linear-gauge__zone"
        :style="{ ...along(z.start, z.size), background: z.color }"
      />
      <div class="linear-gauge__bar" :style="{ ...along(0, fraction), background: barColor }" />
      <div v-if="target !== null" class="linear-gauge__target" :style="at(pos(target))" :title="`Target ${target}`" />
      <div class="linear-gauge__scale">
        <span v-for="t in tickValues" :key="t" class="linear-gauge__tick" :style="at(pos(t))">{{ t }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.linear-gauge {
  display: inline-flex;
  flex-direction: column;
  gap: 6px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.linear-gauge--vertical {
  align-items: center;
}
.linear-gauge__header {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  font-size: 0.85rem;
}
.linear-gauge__value {
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.linear-gauge__track {
  position: relative;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.06);
  border-radius: 2px;
  margin-bottom: 18px;
}
.linear-gauge--vertical .linear-gauge__track {
  margin: 0 0 0 28px;
}
.linear-gauge__zone {
  position: absolute;
  opacity: 0.2;
}
.linear-gauge--horizontal .linear-gauge__zone {
  top: 0;
  bottom: 0;
}
.linear-gauge--vertical .linear-gauge__zone {
  left: 0;
  right: 0;
}
.linear-gauge__bar {
  position: absolute;
  border-radius: 1px;
  transition: all 0.5s ease;
}
.linear-gauge--horizontal .linear-gauge__bar {
  top: 3px;
  bottom: 3px;
}
.linear-gauge--vertical .linear-gauge__bar {
  left: 3px;
  right: 3px;
}
.linear-gauge__target {
  position: absolute;
  background: currentColor;
}
.linear-gauge--horizontal .linear-gauge__target {
  top: -3px;
  bottom: -3px;
  width: 2px;
  transform: translateX(-50%);
}
.linear-gauge--vertical .linear-gauge__target {
  left: -3px;
  right: -3px;
  height: 2px;
  transform: translateY(50%);
}
.linear-gauge__tick {
  position: absolute;
  font-size: 10px;
  opacity: 0.6;
  white-space: nowrap;
}
.linear-gauge--horizontal .linear-gauge__tick {
  top: calc(100% + 2px);
  transform: translateX(-50%);
}
.linear-gauge--vertical .linear-gauge__tick {
  right: calc(100% + 4px);
  transform: translateY(50%);
}
@media (prefers-reduced-motion: reduce) {
  .linear-gauge__bar {
    transition: none;
  }
}
</style>
