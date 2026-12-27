<script setup lang="ts">
import { computed, useId } from 'vue'
import { resolveColor } from '../utils/color'
import { clamp, formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    /** Fill level in percent of the capacity */
    level?: number
    capacity?: number
    unit?: string
    /** Bulk material color */
    color?: string
    highAlarm?: number
    lowAlarm?: number
    filling?: boolean
    discharging?: boolean
    width?: number
    height?: number
    label?: string
    locale?: string
    labels?: Partial<Record<'filling' | 'discharging' | 'high' | 'low', string>>
  }>(),
  {
    level: 0,
    capacity: 50,
    unit: 't',
    color: 'warning',
    highAlarm: 90,
    lowAlarm: 15,
    filling: false,
    discharging: false,
    width: 140,
    height: 240,
    label: '',
    locale: undefined,
    labels: () => ({}),
  },
)

const t = computed(() => ({ filling: 'Filling', discharging: 'Discharging', high: 'High', low: 'Low', ...props.labels }))
const clipId = `silo-clip-${useId()}`
const pct = computed(() => clamp(props.level, 0, 100))
// Silo geometry in a 100 x 160 box: cylinder 15..105, cone 105..145, outlet to 155.
// The level maps linearly onto the height between outlet and top (display, not volume).
const TOP = 15
const OUTLET = 145
const materialY = computed(() => OUTLET - (pct.value / 100) * (OUTLET - TOP))
// Angle of repose: a heap on top of the material when filling
const heap = computed(() => (props.filling && pct.value > 2 ? 8 : 0))
const material = computed(() => resolveColor(props.color))
const alarm = computed(() => (pct.value >= props.highAlarm ? 'high' : pct.value <= props.lowAlarm ? 'low' : null))
const mass = computed(() => (pct.value / 100) * props.capacity)
const levelY = (p: number) => OUTLET - (p / 100) * (OUTLET - TOP)
</script>

<template>
  <figure
    class="silo"
    :class="[alarm ? `silo--${alarm}` : '', { 'silo--discharging': discharging, 'silo--filling': filling }]"
    role="img"
    :aria-label="`${label || 'Silo'}: ${formatNumber(pct, 0, locale)} %`"
    :style="{ '--silo-material': material }"
  >
    <svg viewBox="0 0 100 160" :width="width" :height="height">
      <defs>
        <clipPath :id="clipId">
          <path d="M 20 15 L 80 15 L 80 105 L 56 145 L 44 145 L 20 105 Z" />
        </clipPath>
      </defs>
      <g :clip-path="`url(#${clipId})`">
        <path
          :d="`M 0 ${materialY} L 50 ${materialY - heap} L 100 ${materialY} L 100 160 L 0 160 Z`"
          class="silo__material"
          data-testid="silo-material"
        />
      </g>
      <path d="M 20 15 L 80 15 L 80 105 L 56 145 L 44 145 L 20 105 Z" class="silo__shell" />
      <path d="M 20 15 L 50 3 L 80 15" class="silo__roof" />
      <line x1="44" y1="145" x2="44" y2="156" class="silo__shell" />
      <line x1="56" y1="145" x2="56" y2="156" class="silo__shell" />
      <line v-for="m in [highAlarm, lowAlarm]" :key="m" x1="80" x2="88" :y1="levelY(m)" :y2="levelY(m)" class="silo__mark" />
      <g v-if="filling" class="silo__stream"><line x1="50" y1="3" :x2="50" :y2="materialY - heap" /></g>
      <g v-if="discharging" class="silo__stream"><line x1="50" y1="146" x2="50" y2="160" /></g>
    </svg>
    <figcaption class="silo__caption">
      <span v-if="label" class="silo__label">{{ label }}</span>
      <span class="silo__level" data-testid="silo-level">{{ formatNumber(pct, 0, locale) }} %</span>
      <span class="silo__mass">{{ formatNumber(mass, 1, locale) }} {{ unit }}</span>
      <span v-if="filling" class="silo__badge">{{ t.filling }}</span>
      <span v-if="discharging" class="silo__badge">{{ t.discharging }}</span>
      <span v-if="alarm" class="silo__badge silo__badge--alarm">{{ t[alarm] }}</span>
    </figcaption>
  </figure>
</template>

<style scoped>
.silo {
  margin: 0;
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  --silo-line: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.55);
}
.silo__shell,
.silo__roof {
  fill: none;
  stroke: var(--silo-line);
  stroke-width: 2;
  stroke-linejoin: round;
}
.silo__material {
  fill: var(--silo-material);
  opacity: 0.55;
  transition: d 0.6s;
}
.silo__mark {
  stroke: var(--silo-line);
  stroke-width: 1.5;
}
.silo__stream line {
  stroke: var(--silo-material);
  stroke-width: 3;
  stroke-dasharray: 2 3;
  animation: silo-stream 0.6s linear infinite;
}
.silo__caption {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 2px 8px;
  max-width: 200px;
  font-size: 0.8125rem;
}
.silo__label {
  width: 100%;
  text-align: center;
}
.silo__level {
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.silo__mass {
  opacity: 0.8;
  font-variant-numeric: tabular-nums;
}
.silo__badge {
  font-size: 0.6875rem;
  padding: 0 4px;
  border-radius: 3px;
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.35);
}
.silo__badge--alarm {
  border-color: rgb(var(--v-theme-error, 176, 0, 32));
  color: rgb(var(--v-theme-error, 176, 0, 32));
}
@keyframes silo-stream {
  to {
    stroke-dashoffset: -10;
  }
}
@media (prefers-reduced-motion: reduce) {
  .silo__stream line {
    animation: none;
  }
}
</style>
