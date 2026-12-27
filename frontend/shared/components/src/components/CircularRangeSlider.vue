<script setup lang="ts">
import { computed, ref } from 'vue'
import { resolveColor } from '../utils/color'
import { angleFromPoint, clamp, describeArc, linearTicks, polarToCartesian, snapToStep, toFraction } from '../utils/math'

type Handle = 0 | 1

const props = withDefaults(
  defineProps<{
    min?: number
    max?: number
    step?: number
    /** Minimum distance between start and end */
    minRange?: number
    size?: number
    color?: string
    label?: string
    ticks?: number
    disabled?: boolean
    formatValue?: (value: number) => string
  }>(),
  {
    min: 0,
    max: 100,
    step: 1,
    minRange: 0,
    size: 240,
    color: 'primary',
    label: 'Range',
    ticks: 9,
    disabled: false,
    formatValue: (v: number) => String(v),
  },
)

const model = defineModel<[number, number]>({ default: () => [20, 60] })

const C = 100
const R = 78
const span = computed(() => props.max - props.min)
const angleOf = (v: number) => toFraction(v, props.min, props.max) * 360
const valueOfAngle = (deg: number) => props.min + (deg / 360) * span.value

const startAngle = computed(() => angleOf(model.value[0]))
const endAngle = computed(() => angleOf(model.value[1]))
const rangeArc = computed(() => describeArc(C, C, R, startAngle.value, endAngle.value))
const handles = computed(() => [polarToCartesian(C, C, R, startAngle.value), polarToCartesian(C, C, R, endAngle.value)])
const stroke = computed(() => resolveColor(props.color))

const tickMarks = computed(() =>
  linearTicks(props.min, props.max, props.ticks)
    .slice(0, -1) // last tick coincides with first on a full circle
    .map((t) => ({ value: t, pos: polarToCartesian(C, C, R - 30, angleOf(t)) })),
)

// -----------------------------------------------------------------------------
// Value updates with ordering constraint (handles cannot cross)
// -----------------------------------------------------------------------------
function update(handle: Handle, raw: number): void {
  if (props.disabled) return
  const [start, end] = model.value
  let v = snapToStep(raw, props.min, props.max, props.step)
  v = handle === 0 ? clamp(v, props.min, end - props.minRange) : clamp(v, start + props.minRange, props.max)
  const next: [number, number] = handle === 0 ? [v, end] : [start, v]
  if (next[0] !== start || next[1] !== end) model.value = next
}

// -----------------------------------------------------------------------------
// Pointer handling
// -----------------------------------------------------------------------------
const svgRef = ref<SVGSVGElement | null>(null)
const active = ref<Handle | null>(null)

function pointerValue(e: PointerEvent): number {
  const rect = svgRef.value!.getBoundingClientRect()
  const x = ((e.clientX - rect.left) / rect.width) * 200
  const y = ((e.clientY - rect.top) / rect.height) * 200
  return valueOfAngle(angleFromPoint(C, C, x, y))
}

function onHandleDown(handle: Handle, e: PointerEvent): void {
  if (props.disabled) return
  e.stopPropagation()
  active.value = handle
  svgRef.value?.setPointerCapture?.(e.pointerId)
}

function onTrackDown(e: PointerEvent): void {
  if (props.disabled) return
  const v = pointerValue(e)
  const handle: Handle = Math.abs(v - model.value[0]) <= Math.abs(v - model.value[1]) ? 0 : 1
  active.value = handle
  svgRef.value?.setPointerCapture?.(e.pointerId)
  update(handle, v)
}

function onPointerMove(e: PointerEvent): void {
  if (active.value === null) return
  const current = model.value[active.value]
  let v = pointerValue(e)
  // Prevent jumping across the 12 o'clock seam: stick to the nearest boundary.
  if (Math.abs(v - current) > span.value / 2) v = current > props.min + span.value / 2 ? props.max : props.min
  update(active.value, v)
}

function onPointerUp(e: PointerEvent): void {
  active.value = null
  svgRef.value?.releasePointerCapture?.(e.pointerId)
}

// -----------------------------------------------------------------------------
// Keyboard (each handle is an ARIA slider)
// -----------------------------------------------------------------------------
function onKeydown(handle: Handle, e: KeyboardEvent): void {
  const value = model.value[handle]
  const big = Math.max(props.step, span.value / 12)
  const map: Record<string, number> = {
    ArrowUp: value + props.step,
    ArrowRight: value + props.step,
    ArrowDown: value - props.step,
    ArrowLeft: value - props.step,
    PageUp: value + big,
    PageDown: value - big,
    Home: props.min,
    End: props.max,
  }
  if (!(e.key in map)) return
  e.preventDefault()
  update(handle, map[e.key]!)
}
</script>

<template>
  <div class="crs" :class="{ 'crs--disabled': disabled }" role="group" :aria-label="label">
    <svg
      ref="svgRef"
      viewBox="0 0 200 200"
      :width="size"
      :height="size"
      @pointermove="onPointerMove"
      @pointerup="onPointerUp"
      @pointercancel="onPointerUp"
    >
      <circle :cx="C" :cy="C" :r="R" class="crs__track" @pointerdown="onTrackDown" />
      <path v-if="rangeArc" :d="rangeArc" :stroke="stroke" class="crs__range" @pointerdown="onTrackDown" />

      <text
        v-for="t in tickMarks"
        :key="t.value"
        :x="t.pos.x"
        :y="t.pos.y"
        text-anchor="middle"
        dominant-baseline="middle"
        class="crs__tick"
      >
        {{ formatValue(t.value) }}
      </text>

      <g
        v-for="(h, i) in handles"
        :key="i"
        role="slider"
        :tabindex="disabled ? -1 : 0"
        :aria-label="i === 0 ? `${label} start` : `${label} end`"
        :aria-valuemin="i === 0 ? min : model[0] + minRange"
        :aria-valuemax="i === 0 ? model[1] - minRange : max"
        :aria-valuenow="model[i]"
        :aria-valuetext="formatValue(model[i]!)"
        class="crs__handle"
        :class="{ 'crs__handle--active': active === i }"
        @pointerdown="onHandleDown(i as Handle, $event)"
        @keydown="onKeydown(i as Handle, $event)"
      >
        <circle :cx="h.x" :cy="h.y" r="8" :stroke="stroke" class="crs__handle-knob" />
      </g>

      <text x="100" y="92" text-anchor="middle" class="crs__readout">
        {{ formatValue(model[0]) }} – {{ formatValue(model[1]) }}
      </text>
      <text x="100" y="114" text-anchor="middle" class="crs__sub">Δ {{ formatValue(model[1] - model[0]) }}</text>
    </svg>
  </div>
</template>

<style scoped>
.crs {
  display: inline-block;
  user-select: none;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.crs svg {
  touch-action: none;
}
.crs--disabled {
  opacity: 0.5;
  pointer-events: none;
}
.crs__track {
  fill: none;
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.08);
  stroke-width: 10;
  cursor: pointer;
}
.crs__range {
  fill: none;
  stroke-width: 10;
  cursor: pointer;
}
.crs__tick {
  font-size: 9px;
  fill: currentColor;
  opacity: 0.55;
}
.crs__handle {
  cursor: grab;
  outline: none;
}
.crs__handle-knob {
  fill: rgb(var(--v-theme-surface, 255, 255, 255));
  stroke-width: 3;
}
.crs__handle:focus-visible .crs__handle-knob,
.crs__handle--active .crs__handle-knob {
  stroke: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.crs__readout {
  font-size: 17px;
  font-weight: 600;
  fill: currentColor;
  font-variant-numeric: tabular-nums;
}
.crs__sub {
  font-size: 11px;
  fill: currentColor;
  opacity: 0.6;
}
</style>
