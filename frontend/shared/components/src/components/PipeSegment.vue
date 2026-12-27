<script setup lang="ts">
import { computed } from 'vue'
import type { FlowDirection } from '../types'
import { resolveColor } from '../utils/color'
import { clamp } from '../utils/math'

const props = withDefaults(
  defineProps<{
    /** Length of the pipe in px */
    length?: number
    orientation?: 'horizontal' | 'vertical'
    flowing?: boolean
    direction?: FlowDirection
    /** Relative flow 0..1, controls the animation speed */
    rate?: number
    /** Medium color (theme name or CSS color) */
    color?: string
    thickness?: number
    label?: string
    /** Arrow head at the outlet */
    arrow?: boolean
  }>(),
  {
    length: 200,
    orientation: 'horizontal',
    flowing: false,
    direction: 'forward',
    rate: 0.5,
    color: 'info',
    thickness: 8,
    label: '',
    arrow: true,
  },
)

const pad = computed(() => props.thickness + 6)
const box = computed(() => ({ w: props.length, h: pad.value * 2 }))
const mid = computed(() => pad.value)
const head = computed(() => props.thickness * 1.6)
const x1 = computed(() => 0)
const x2 = computed(() => props.length - (props.arrow ? head.value : 0))
// Lower rate = slower dash movement; 0 rate stops visually
const duration = computed(() => `${(1.6 / clamp(props.rate, 0.05, 1)).toFixed(2)}s`)
const mediumColor = computed(() => resolveColor(props.color))
const reverse = computed(() => props.direction === 'reverse')
const arrowPath = computed(() => {
  const h = head.value
  const y = mid.value
  return reverse.value
    ? `M ${h} ${y - h * 0.6} L 0 ${y} L ${h} ${y + h * 0.6} Z`
    : `M ${props.length - h} ${y - h * 0.6} L ${props.length} ${y} L ${props.length - h} ${y + h * 0.6} Z`
})
const lineStart = computed(() => (reverse.value && props.arrow ? head.value : x1.value))
const lineEnd = computed(() => (reverse.value ? props.length : x2.value))
const state = computed(() => (props.flowing ? 'flowing' : 'idle'))
</script>

<template>
  <figure
    class="pipe"
    :class="[`pipe--${orientation}`, { 'pipe--flowing': flowing, 'pipe--reverse': reverse }]"
    role="img"
    :aria-label="`${label || 'Pipe'}: ${state}`"
    :style="{ '--pipe-medium': mediumColor, '--pipe-duration': duration }"
  >
    <svg
      :viewBox="`0 0 ${box.w} ${box.h}`"
      :width="orientation === 'horizontal' ? box.w : box.h"
      :height="orientation === 'horizontal' ? box.h : box.w"
      class="pipe__svg"
    >
      <g :transform="orientation === 'vertical' ? `rotate(90 ${box.h / 2} ${box.h / 2})` : undefined">
        <line :x1="lineStart" :y1="mid" :x2="lineEnd" :y2="mid" class="pipe__wall" :stroke-width="thickness + 4" />
        <line :x1="lineStart" :y1="mid" :x2="lineEnd" :y2="mid" class="pipe__medium" :stroke-width="thickness" />
        <line
          v-if="flowing"
          :x1="lineStart"
          :y1="mid"
          :x2="lineEnd"
          :y2="mid"
          class="pipe__flow"
          :stroke-width="Math.max(2, thickness / 3)"
          data-testid="pipe-flow"
        />
        <path v-if="arrow" :d="arrowPath" class="pipe__arrow" />
      </g>
    </svg>
    <figcaption v-if="label" class="pipe__caption">{{ label }}</figcaption>
  </figure>
</template>

<style scoped>
.pipe {
  margin: 0;
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.pipe--vertical {
  flex-direction: row;
}
.pipe__wall {
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.35);
  stroke-linecap: butt;
}
.pipe__medium {
  stroke: rgb(var(--v-theme-surface, 255, 255, 255));
  stroke-linecap: butt;
}
.pipe--flowing .pipe__medium {
  stroke: var(--pipe-medium);
  opacity: 0.35;
}
.pipe__flow {
  stroke: var(--pipe-medium);
  stroke-dasharray: 10 8;
  animation: pipe-flow var(--pipe-duration) linear infinite;
}
.pipe--reverse .pipe__flow {
  animation-direction: reverse;
}
.pipe__arrow {
  fill: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.35);
}
.pipe--flowing .pipe__arrow {
  fill: var(--pipe-medium);
}
.pipe__caption {
  font-size: 0.75rem;
  opacity: 0.75;
}
@keyframes pipe-flow {
  to {
    stroke-dashoffset: -36;
  }
}
@media (prefers-reduced-motion: reduce) {
  .pipe__flow {
    animation: none;
  }
}
</style>
