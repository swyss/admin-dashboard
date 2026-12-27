<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    kind?: 'valve' | 'pump'
    /** Valve open / pump running */
    active?: boolean
    fault?: boolean
    size?: number
    label?: string
    showPipes?: boolean
  }>(),
  { kind: 'valve', active: false, fault: false, size: 120, label: '', showPipes: true },
)

const stateText = computed(() => {
  if (props.fault) return 'fault'
  if (props.kind === 'valve') return props.active ? 'open' : 'closed'
  return props.active ? 'running' : 'stopped'
})

const stateClass = computed(() => `process-symbol--${props.fault ? 'fault' : props.active ? 'active' : 'inactive'}`)
</script>

<template>
  <figure class="process-symbol" :class="stateClass" role="img" :aria-label="`${label || kind}: ${stateText}`">
    <svg viewBox="0 0 160 100" :width="size" :height="(size * 100) / 160">
      <g v-if="showPipes" class="process-symbol__pipe">
        <line x1="0" y1="50" x2="52" y2="50" />
        <line x1="108" y1="50" x2="160" y2="50" />
      </g>

      <!-- ISA-5.1 style gate valve (bow tie) with actuator -->
      <g v-if="kind === 'valve'">
        <line x1="80" y1="50" x2="80" y2="24" class="process-symbol__line" />
        <rect x="70" y="12" width="20" height="12" class="process-symbol__line" />
        <path d="M 52 32 L 80 50 L 52 68 Z M 108 32 L 80 50 L 108 68 Z" class="process-symbol__body" />
      </g>

      <!-- ISA-5.1 style centrifugal pump: circle with flow triangle -->
      <g v-else>
        <circle cx="80" cy="50" r="28" class="process-symbol__body" />
        <path d="M 68 34 L 100 50 L 68 66 Z" class="process-symbol__mark" />
      </g>
    </svg>
    <figcaption v-if="label" class="process-symbol__caption">
      {{ label }} <span class="process-symbol__state">{{ stateText }}</span>
    </figcaption>
  </figure>
</template>

<style scoped>
.process-symbol {
  margin: 0;
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  --ps-color: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.45);
}
.process-symbol--active {
  --ps-color: rgb(var(--v-theme-success, 76, 175, 80));
}
.process-symbol--fault {
  --ps-color: rgb(var(--v-theme-error, 176, 0, 32));
}
.process-symbol__pipe line {
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.35);
  stroke-width: 4;
}
.process-symbol__body {
  fill: transparent;
  stroke: var(--ps-color);
  stroke-width: 2.5;
  stroke-linejoin: round;
}
.process-symbol--active .process-symbol__body,
.process-symbol--fault .process-symbol__body {
  fill: var(--ps-color);
}
.process-symbol__mark {
  fill: none;
  stroke: var(--ps-color);
  stroke-width: 2;
  stroke-linejoin: round;
}
.process-symbol--active .process-symbol__mark,
.process-symbol--fault .process-symbol__mark {
  stroke: rgb(var(--v-theme-surface, 255, 255, 255));
}
.process-symbol__line {
  fill: none;
  stroke: var(--ps-color);
  stroke-width: 2.5;
}
.process-symbol__caption {
  font-size: 0.8125rem;
}
.process-symbol__state {
  margin-left: 4px;
  font-size: 0.75rem;
  text-transform: uppercase;
  opacity: 0.65;
}
.process-symbol--fault .process-symbol__state {
  color: rgb(var(--v-theme-error, 176, 0, 32));
  opacity: 1;
}
</style>
