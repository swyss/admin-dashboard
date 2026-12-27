<script setup lang="ts">
import { computed } from 'vue'
import type { BlinkMode, LedState } from '../types'
import { resolveColor } from '../utils/color'

const props = withDefaults(
  defineProps<{
    state?: LedState
    blink?: BlinkMode
    size?: number
    label?: string
    color?: string | null
  }>(),
  { state: 'ok', blink: false, size: 16, label: '', color: null },
)

const STATE_COLORS: Record<LedState, string> = {
  ok: 'success',
  warning: 'warning',
  error: 'error',
  info: 'info',
  off: '#9e9e9e',
}

const ledColor = computed(() => resolveColor(props.color ?? STATE_COLORS[props.state]))
const isOff = computed(() => props.state === 'off')
</script>

<template>
  <span class="status-led" role="status" :aria-label="`${label || 'Status'}: ${state}`">
    <span
      class="status-led__lamp"
      :class="[{ 'status-led__lamp--off': isOff }, blink && !isOff ? `status-led__lamp--blink-${blink}` : '']"
      :style="{ width: `${size}px`, height: `${size}px`, '--led-color': ledColor }"
    />
    <span v-if="label" class="status-led__label">{{ label }}</span>
  </span>
</template>

<style scoped>
.status-led {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.status-led__lamp {
  flex-shrink: 0;
  border-radius: 50%;
  background: var(--led-color);
}
.status-led__lamp--off {
  background: transparent;
  box-shadow: inset 0 0 0 2px rgba(var(--v-theme-on-surface, 0, 0, 0), 0.3);
}
.status-led__lamp--blink-slow {
  animation: led-blink 1.6s steps(1, end) infinite;
}
.status-led__lamp--blink-fast {
  animation: led-blink 0.5s steps(1, end) infinite;
}
.status-led__label {
  font-size: 0.875rem;
}
@keyframes led-blink {
  50% {
    opacity: 0.25;
  }
}
@media (prefers-reduced-motion: reduce) {
  .status-led__lamp--blink-slow,
  .status-led__lamp--blink-fast {
    animation-duration: 3s;
  }
}
</style>
