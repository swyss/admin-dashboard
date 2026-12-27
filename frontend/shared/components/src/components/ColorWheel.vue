<script setup lang="ts">
import { computed, ref } from 'vue'
import { hexToHsv, hsvToHex } from '../utils/smarthome'

const props = withDefaults(
  defineProps<{ modelValue?: string | null; size?: number; disabled?: boolean; label?: string }>(),
  { modelValue: null, size: 180, disabled: false, label: 'Colour' },
)
const emit = defineEmits<{
  'update:modelValue': [value: string]
  /** While dragging (for live previews); update:modelValue follows on release */
  input: [value: string]
}>()

const wheel = ref<HTMLElement | null>(null)
const dragging = ref(false)
const draft = ref<string | null>(null)
const current = computed(() => draft.value ?? props.modelValue ?? '#ffffff')
const hsv = computed(() => hexToHsv(current.value))
// Marker position: angle = hue (0° at the top, clockwise like the conic gradient), radius = saturation
const marker = computed(() => {
  const angle = (hsv.value.h - 90) * (Math.PI / 180)
  const r = hsv.value.s * 50
  return { left: `${50 + r * Math.cos(angle)}%`, top: `${50 + r * Math.sin(angle)}%` }
})

function pick(event: PointerEvent): string | null {
  const box = wheel.value?.getBoundingClientRect()
  if (!box || box.width === 0) return null
  const x = event.clientX - (box.left + box.width / 2)
  const y = event.clientY - (box.top + box.height / 2)
  const s = Math.min(1, Math.hypot(x, y) / (box.width / 2))
  const h = ((Math.atan2(y, x) * 180) / Math.PI + 90 + 360) % 360
  return hsvToHex(h, s)
}

function down(event: PointerEvent): void {
  if (props.disabled) return
  dragging.value = true
  ;(event.currentTarget as HTMLElement).setPointerCapture?.(event.pointerId)
  move(event)
}
function move(event: PointerEvent): void {
  if (!dragging.value) return
  const value = pick(event)
  if (value) {
    draft.value = value
    emit('input', value)
  }
}
function up(): void {
  if (!dragging.value) return
  dragging.value = false
  if (draft.value) emit('update:modelValue', draft.value)
  draft.value = null
}
/** Keyboard: left/right = hue ±10°, up/down = saturation ±10 % */
function key(event: KeyboardEvent): void {
  if (props.disabled) return
  const { h, s } = hsv.value
  const next: Record<string, [number, number]> = {
    ArrowLeft: [(h + 350) % 360, s],
    ArrowRight: [(h + 10) % 360, s],
    ArrowUp: [h, Math.min(1, s + 0.1)],
    ArrowDown: [h, Math.max(0, s - 0.1)],
  }
  const target = next[event.key]
  if (!target) return
  event.preventDefault()
  emit('update:modelValue', hsvToHex(target[0], target[1]))
}
</script>

<template>
  <div
    ref="wheel"
    class="cwheel"
    :class="{ 'cwheel--disabled': disabled }"
    :style="{ width: `${size}px`, height: `${size}px` }"
    role="slider"
    tabindex="0"
    :aria-label="label"
    :aria-valuetext="current"
    :aria-disabled="disabled"
    data-testid="color-wheel"
    @pointerdown="down"
    @pointermove="move"
    @pointerup="up"
    @pointercancel="up"
    @keydown="key"
  >
    <span class="cwheel__marker" :style="{ ...marker, background: current }" />
  </div>
</template>

<style scoped>
.cwheel {
  position: relative;
  flex-shrink: 0;
  border-radius: 50%;
  background:
    radial-gradient(circle closest-side, #fff, rgba(255, 255, 255, 0)),
    conic-gradient(red, yellow, lime, cyan, blue, magenta, red);
  cursor: crosshair;
  touch-action: none;
  outline-offset: 3px;
}
.cwheel:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
}
.cwheel--disabled {
  filter: grayscale(0.8);
  opacity: 0.5;
  cursor: default;
}
.cwheel__marker {
  position: absolute;
  width: 18px;
  height: 18px;
  margin: -9px 0 0 -9px;
  border-radius: 50%;
  border: 3px solid #fff;
  box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.4), 0 1px 3px rgba(0, 0, 0, 0.4);
  pointer-events: none;
}
</style>
