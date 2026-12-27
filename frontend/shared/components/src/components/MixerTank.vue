<script setup lang="ts">
import { computed, useId } from 'vue'
import { resolveColor } from '../utils/color'
import { clamp, formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    /** Fill level in percent */
    level?: number
    capacity?: number
    unit?: string
    temperature?: number | null
    temperatureUnit?: string
    agitatorRunning?: boolean
    /** Agitator speed in rpm (optional, shown and used for the animation) */
    agitatorSpeed?: number | null
    heating?: boolean
    cooling?: boolean
    color?: string
    highAlarm?: number
    lowAlarm?: number
    width?: number
    height?: number
    label?: string
    locale?: string
    labels?: Partial<Record<'heating' | 'cooling' | 'agitator' | 'high' | 'low', string>>
  }>(),
  {
    level: 0,
    capacity: 2000,
    unit: 'L',
    temperature: null,
    temperatureUnit: '°C',
    agitatorRunning: false,
    agitatorSpeed: null,
    heating: false,
    cooling: false,
    color: 'info',
    highAlarm: 90,
    lowAlarm: 10,
    width: 180,
    height: 240,
    label: '',
    locale: undefined,
    labels: () => ({}),
  },
)

const t = computed(() => ({ heating: 'Heating', cooling: 'Cooling', agitator: 'Agitator', high: 'High', low: 'Low', ...props.labels }))
const clipId = `mixer-clip-${useId()}`
const pct = computed(() => clamp(props.level, 0, 100))
const volume = computed(() => (pct.value / 100) * props.capacity)
// Vessel geometry in a 100 x 140 box: cylindrical part 20..110, dished bottom to 130
const TOP = 20
const BOTTOM = 130
const liquidY = computed(() => BOTTOM - (pct.value / 100) * (BOTTOM - TOP))
const alarm = computed(() => (pct.value >= props.highAlarm ? 'high' : pct.value <= props.lowAlarm ? 'low' : null))
const liquid = computed(() => resolveColor(props.color))
const spinDuration = computed(() => {
  const rpm = props.agitatorSpeed ?? 60
  return `${clamp(60 / Math.max(rpm, 1), 0.25, 4).toFixed(2)}s`
})
const jacket = computed(() => (props.heating ? 'heating' : props.cooling ? 'cooling' : null))
</script>

<template>
  <figure
    class="mixer"
    :class="[{ 'mixer--spin': agitatorRunning }, alarm ? `mixer--${alarm}` : '', jacket ? `mixer--${jacket}` : '']"
    role="img"
    :aria-label="`${label || 'Mixer'}: ${formatNumber(pct, 0, locale)} %`"
    :style="{ '--mixer-liquid': liquid, '--mixer-spin': spinDuration }"
  >
    <svg viewBox="0 0 100 140" :width="width" :height="height">
      <defs>
        <clipPath :id="clipId">
          <path d="M 15 20 L 15 110 Q 15 130 50 130 Q 85 130 85 110 L 85 20 Z" />
        </clipPath>
      </defs>
      <!-- Heating / cooling jacket -->
      <path d="M 10 40 L 10 112 Q 10 136 50 136 Q 90 136 90 112 L 90 40" class="mixer__jacket" />
      <g :clip-path="`url(#${clipId})`">
        <rect x="0" :y="liquidY" width="100" :height="140 - liquidY" class="mixer__liquid" />
      </g>
      <path d="M 15 20 L 15 110 Q 15 130 50 130 Q 85 130 85 110 L 85 20 Q 50 8 15 20 Z" class="mixer__vessel" />
      <line v-for="m in [highAlarm, lowAlarm]" :key="m" x1="85" :x2="93" :y1="BOTTOM - (m / 100) * (BOTTOM - TOP)" :y2="BOTTOM - (m / 100) * (BOTTOM - TOP)" class="mixer__mark" />
      <!-- Agitator: motor, shaft and impeller -->
      <rect x="42" y="0" width="16" height="10" rx="2" class="mixer__motor" />
      <line x1="50" y1="10" x2="50" y2="112" class="mixer__shaft" />
      <g class="mixer__impeller">
        <path d="M 30 112 L 70 112 M 30 106 L 30 118 M 70 106 L 70 118" />
      </g>
    </svg>
    <figcaption class="mixer__caption">
      <span v-if="label" class="mixer__label">{{ label }}</span>
      <span class="mixer__level" data-testid="mixer-level">{{ formatNumber(pct, 0, locale) }} %</span>
      <span class="mixer__volume">{{ formatNumber(volume, 0, locale) }} {{ unit }}</span>
      <span v-if="temperature !== null" class="mixer__temp">{{ formatNumber(temperature, 1, locale) }} {{ temperatureUnit }}</span>
      <span v-if="jacket" class="mixer__badge mixer__badge--jacket">{{ t[jacket] }}</span>
      <span v-if="agitatorRunning" class="mixer__badge">{{ t.agitator }}{{ agitatorSpeed !== null ? ` ${formatNumber(agitatorSpeed, 0, locale)} rpm` : '' }}</span>
      <span v-if="alarm" class="mixer__badge mixer__badge--alarm">{{ t[alarm] }}</span>
    </figcaption>
  </figure>
</template>

<style scoped>
.mixer {
  margin: 0;
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  --mixer-line: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.55);
}
.mixer__vessel {
  fill: none;
  stroke: var(--mixer-line);
  stroke-width: 2;
}
.mixer__liquid {
  fill: var(--mixer-liquid);
  opacity: 0.45;
  transition: y 0.6s, height 0.6s;
}
.mixer__jacket {
  fill: none;
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.2);
  stroke-width: 2;
  stroke-dasharray: 4 3;
}
.mixer--heating .mixer__jacket {
  stroke: rgb(var(--v-theme-warning, 251, 140, 0));
  stroke-dasharray: none;
  stroke-width: 3;
}
.mixer--cooling .mixer__jacket {
  stroke: rgb(var(--v-theme-info, 33, 150, 243));
  stroke-dasharray: none;
  stroke-width: 3;
}
.mixer__mark {
  stroke: var(--mixer-line);
  stroke-width: 1.5;
}
.mixer__motor {
  fill: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.15);
  stroke: var(--mixer-line);
  stroke-width: 1.5;
}
.mixer__shaft {
  stroke: var(--mixer-line);
  stroke-width: 2;
}
.mixer__impeller path {
  fill: none;
  stroke: var(--mixer-line);
  stroke-width: 3;
  stroke-linecap: round;
}
.mixer--spin .mixer__motor {
  fill: rgb(var(--v-theme-success, 76, 175, 80));
}
.mixer__impeller {
  transform-origin: 50px 112px;
}
.mixer--spin .mixer__impeller {
  animation: mixer-spin var(--mixer-spin) ease-in-out infinite;
}
.mixer__caption {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  align-items: baseline;
  gap: 2px 8px;
  max-width: 220px;
  font-size: 0.8125rem;
}
.mixer__label {
  width: 100%;
  text-align: center;
}
.mixer__level {
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.mixer__volume,
.mixer__temp {
  opacity: 0.8;
  font-variant-numeric: tabular-nums;
}
.mixer__badge {
  font-size: 0.6875rem;
  padding: 0 4px;
  border-radius: 3px;
  border: 1px solid rgb(var(--v-theme-success, 76, 175, 80));
  color: rgb(var(--v-theme-success, 76, 175, 80));
}
.mixer__badge--jacket {
  border-color: currentColor;
  color: rgb(var(--v-theme-warning, 251, 140, 0));
}
.mixer--cooling .mixer__badge--jacket {
  color: rgb(var(--v-theme-info, 33, 150, 243));
}
.mixer__badge--alarm {
  border-color: rgb(var(--v-theme-error, 176, 0, 32));
  color: rgb(var(--v-theme-error, 176, 0, 32));
}
/* A 2D impeller "rotates" by flipping its horizontal scale */
@keyframes mixer-spin {
  50% {
    transform: scaleX(-1);
  }
}
@media (prefers-reduced-motion: reduce) {
  .mixer--spin .mixer__impeller {
    animation: none;
  }
}
</style>
