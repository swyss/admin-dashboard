<script setup lang="ts">
import { computed, ref } from 'vue'
import { resolveColor } from '../utils/color'
import { describeArc, formatNumber, polarToCartesian, snapToStep, toFraction } from '../utils/math'

const props = withDefaults(
  defineProps<{
    min?: number
    max?: number
    step?: number
    size?: number
    label?: string
    unit?: string
    decimals?: number
    color?: string
    disabled?: boolean
    /** Pixels of vertical drag for the full range */
    dragRange?: number
  }>(),
  {
    min: 0,
    max: 100,
    step: 1,
    size: 120,
    label: '',
    unit: '',
    decimals: 0,
    color: 'primary',
    disabled: false,
    dragRange: 200,
  },
)

const model = defineModel<number>({ default: 0 })

const START = -135
const END = 135
const fraction = computed(() => toFraction(model.value, props.min, props.max))
const angle = computed(() => START + fraction.value * (END - START))
const track = describeArc(50, 50, 42, START, END)
const valueArc = computed(() => describeArc(50, 50, 42, START, angle.value))
const indicator = computed(() => polarToCartesian(50, 50, 24, angle.value))
const display = computed(() => `${formatNumber(model.value, props.decimals)} ${props.unit}`.trim())
const strokeColor = computed(() => resolveColor(props.color))

function setValue(v: number): void {
  if (props.disabled) return
  const next = snapToStep(v, props.min, props.max, props.step)
  if (next !== model.value) model.value = next
}

// -----------------------------------------------------------------------------
// Pointer: vertical drag (up = increase), consistent with audio/industrial UIs
// -----------------------------------------------------------------------------
const dragging = ref(false)
let startY = 0
let startValue = 0

function onPointerDown(e: PointerEvent): void {
  if (props.disabled) return
  dragging.value = true
  startY = e.clientY
  startValue = model.value
  ;(e.currentTarget as Element).setPointerCapture?.(e.pointerId)
}
function onPointerMove(e: PointerEvent): void {
  if (!dragging.value) return
  const delta = ((startY - e.clientY) / props.dragRange) * (props.max - props.min)
  setValue(startValue + delta)
}
function onPointerUp(e: PointerEvent): void {
  dragging.value = false
  ;(e.currentTarget as Element).releasePointerCapture?.(e.pointerId)
}
function onWheel(e: WheelEvent): void {
  if (props.disabled) return
  setValue(model.value + (e.deltaY < 0 ? props.step : -props.step))
}

// -----------------------------------------------------------------------------
// Keyboard (WAI-ARIA slider pattern)
// -----------------------------------------------------------------------------
function onKeydown(e: KeyboardEvent): void {
  const big = Math.max(props.step, (props.max - props.min) / 10)
  const actions: Record<string, () => number> = {
    ArrowUp: () => model.value + props.step,
    ArrowRight: () => model.value + props.step,
    ArrowDown: () => model.value - props.step,
    ArrowLeft: () => model.value - props.step,
    PageUp: () => model.value + big,
    PageDown: () => model.value - big,
    Home: () => props.min,
    End: () => props.max,
  }
  const action = actions[e.key]
  if (!action) return
  e.preventDefault()
  setValue(action())
}
</script>

<template>
  <div class="knob" :class="{ 'knob--disabled': disabled, 'knob--dragging': dragging }">
    <svg
      viewBox="0 0 100 100"
      :width="size"
      :height="size"
      role="slider"
      :tabindex="disabled ? -1 : 0"
      :aria-valuemin="min"
      :aria-valuemax="max"
      :aria-valuenow="model"
      :aria-valuetext="display"
      :aria-label="label || 'Rotary knob'"
      :aria-disabled="disabled"
      @pointerdown="onPointerDown"
      @pointermove="onPointerMove"
      @pointerup="onPointerUp"
      @pointercancel="onPointerUp"
      @wheel.prevent="onWheel"
      @keydown="onKeydown"
    >
      <path :d="track" class="knob__track" />
      <path v-if="valueArc" :d="valueArc" class="knob__value" :stroke="strokeColor" />
      <circle cx="50" cy="50" r="30" class="knob__body" />
      <line x1="50" y1="50" :x2="indicator.x" :y2="indicator.y" class="knob__indicator" :stroke="strokeColor" />
    </svg>
    <div class="knob__readout">{{ display }}</div>
    <div v-if="label" class="knob__label">{{ label }}</div>
  </div>
</template>

<style scoped>
.knob {
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  user-select: none;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.knob svg {
  cursor: ns-resize;
  touch-action: none;
  border-radius: 50%;
}
.knob svg:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
  outline-offset: 2px;
}
.knob--disabled {
  opacity: 0.5;
}
.knob--disabled svg {
  cursor: not-allowed;
}
.knob__track {
  fill: none;
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.08);
  stroke-width: 5;
}
.knob__value {
  fill: none;
  stroke-width: 5;
}
.knob__body {
  fill: rgb(var(--v-theme-surface, 255, 255, 255));
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.3);
  stroke-width: 1.5;
}
.knob__indicator {
  stroke-width: 3;
  stroke-linecap: round;
}
.knob__readout {
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.knob__label {
  font-size: 0.8125rem;
  opacity: 0.6;
}
</style>
