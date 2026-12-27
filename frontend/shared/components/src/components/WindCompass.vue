<script setup lang="ts">
import { computed } from 'vue'
import { formatNumber, polarToCartesian } from '../utils/math'

const props = withDefaults(
  defineProps<{
    /** Direction the wind comes FROM, degrees (0 = north, clockwise) */
    bearing: number | null
    speed?: number | null
    gust?: number | null
    unit?: string
    size?: number
    locale?: string
    /** Compass point names, clockwise starting at north (8 entries) */
    points?: string[]
    gustLabel?: string
  }>(),
  {
    speed: null,
    gust: null,
    unit: 'km/h',
    size: 160,
    locale: undefined,
    points: () => ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'],
    gustLabel: 'Gusts',
  },
)

const C = 50
const R = 42
const point = computed(() => {
  if (props.bearing === null) return ''
  const i = Math.round((((props.bearing % 360) + 360) % 360) / 45) % 8
  return props.points[i] ?? ''
})
// Arrow on the ring at the origin of the wind, pointing to the centre
const arrow = computed(() => (props.bearing === null ? null : { angle: props.bearing }))
const cardinal = computed(() =>
  [0, 90, 180, 270].map((deg, i) => ({ text: props.points[i * 2] ?? '', ...polarToCartesian(C, C, R - 8, deg) })),
)
const summary = computed(() =>
  props.bearing === null
    ? 'no wind direction'
    : `${point.value} ${Math.round(props.bearing)}°${props.speed !== null ? `, ${formatNumber(props.speed, 0, props.locale)} ${props.unit}` : ''}`,
)
</script>

<template>
  <figure class="compass" role="img" :aria-label="summary">
    <svg viewBox="0 0 100 100" :width="size" :height="size">
      <circle :cx="C" :cy="C" :r="R" class="compass__ring" />
      <line
        v-for="deg in [0, 45, 90, 135, 180, 225, 270, 315]"
        :key="deg"
        :x1="polarToCartesian(C, C, R, deg).x"
        :y1="polarToCartesian(C, C, R, deg).y"
        :x2="polarToCartesian(C, C, R - 3, deg).x"
        :y2="polarToCartesian(C, C, R - 3, deg).y"
        class="compass__tick"
      />
      <text v-for="c in cardinal" :key="c.text" :x="c.x" :y="c.y" text-anchor="middle" dominant-baseline="middle" class="compass__cardinal">
        {{ c.text }}
      </text>
      <g v-if="arrow" :transform="`rotate(${arrow.angle} ${C} ${C})`" class="compass__arrow">
        <path :d="`M ${C} ${C - R + 11} L ${C - 5} ${C - R + 1} L ${C + 5} ${C - R + 1} Z`" />
      </g>
      <text :x="C" :y="C - 1" text-anchor="middle" class="compass__speed">
        {{ speed === null ? '–' : formatNumber(speed, 0, locale) }}
      </text>
      <text :x="C" :y="C + 9" text-anchor="middle" class="compass__unit">{{ unit }}</text>
    </svg>
    <figcaption class="compass__caption">
      <span>{{ point }}<template v-if="bearing !== null"> · {{ Math.round(bearing) }}°</template></span>
      <span v-if="gust !== null" class="compass__gust">{{ gustLabel }} {{ formatNumber(gust, 0, locale) }} {{ unit }}</span>
    </figcaption>
  </figure>
</template>

<style scoped>
.compass {
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  margin: 0;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.compass__ring {
  fill: none;
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.25);
  stroke-width: 1;
}
.compass__tick {
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.4);
  stroke-width: 1;
}
.compass__cardinal {
  font-size: 7px;
  fill: currentColor;
  opacity: 0.55;
}
.compass__arrow path {
  fill: rgb(var(--v-theme-primary, 25, 118, 210));
}
.compass__speed {
  font-size: 16px;
  font-weight: 600;
  fill: currentColor;
  font-variant-numeric: tabular-nums;
}
.compass__unit {
  font-size: 7px;
  fill: currentColor;
  opacity: 0.6;
}
.compass__caption {
  display: flex;
  gap: 8px;
  font-size: 0.8125rem;
}
.compass__gust {
  opacity: 0.6;
}
</style>
