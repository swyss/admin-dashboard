<script setup lang="ts">
import { computed } from 'vue'
import type { StackLightLayer } from '../types'
import { resolveColor } from '../utils/color'

const props = withDefaults(
  defineProps<{
    layers?: StackLightLayer[]
    size?: number
    label?: string
  }>(),
  {
    layers: () => [
      { color: '#e53935', state: 'off', label: 'Fault' },
      { color: '#fdd835', state: 'off', label: 'Warning' },
      { color: '#43a047', state: 'on', label: 'Running' },
    ],
    size: 48,
    label: 'Stack light',
  },
)

const description = computed(() =>
  props.layers.map((l, i) => `${l.label ?? `Layer ${i + 1}`}: ${l.state}`).join(', '),
)
</script>

<template>
  <div class="stack-light" role="status" :aria-label="`${label}. ${description}`" :style="{ width: `${size}px` }">
    <div
      v-for="(layer, i) in layers"
      :key="i"
      class="stack-light__layer"
      :class="`stack-light__layer--${layer.state}`"
      :style="{ height: `${size * 0.5}px`, '--layer-color': resolveColor(layer.color) }"
      :title="layer.label"
    />
  </div>
</template>

<style scoped>
.stack-light {
  display: inline-flex;
  flex-direction: column;
  gap: 3px;
  padding: 3px;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
  border-radius: 4px;
}
.stack-light__layer {
  width: 100%;
  border-radius: 2px;
  background: var(--layer-color);
}
.stack-light__layer--off {
  background: transparent;
  box-shadow: inset 0 0 0 2px var(--layer-color);
  opacity: 0.35;
}
.stack-light__layer--blink {
  animation: stack-blink 1s steps(1, end) infinite;
}
@keyframes stack-blink {
  50% {
    opacity: 0.25;
  }
}
@media (prefers-reduced-motion: reduce) {
  .stack-light__layer--blink {
    animation-duration: 3s;
  }
}
</style>
