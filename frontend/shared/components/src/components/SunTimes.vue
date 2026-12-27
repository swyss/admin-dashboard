<script setup lang="ts">
import { computed } from 'vue'
import { moonAge, SYNODIC_MONTH } from '../utils/environment'
import { formatDuration, formatTime, toDate } from '../utils/format'

const props = withDefaults(
  defineProps<{
    sunrise: string | null
    sunset: string | null
    /** Current time (default: now) */
    now?: string | number | null
    daylightSeconds?: number | null
    sunshineSeconds?: number | null
    showMoon?: boolean
    locale?: string
    timeZone?: string
    labels?: Partial<{ sunrise: string; sunset: string; daylight: string; sunshine: string; moon: string }>
    /** Eight moon phase names starting with new moon */
    moonPhases?: readonly string[]
  }>(),
  {
    now: null,
    daylightSeconds: null,
    sunshineSeconds: null,
    showMoon: true,
    locale: undefined,
    timeZone: undefined,
    labels: () => ({}),
    moonPhases: () => [
      'New moon',
      'Waxing crescent',
      'First quarter',
      'Waxing gibbous',
      'Full moon',
      'Waning gibbous',
      'Last quarter',
      'Waning crescent',
    ],
  },
)

const t = computed(() => ({ sunrise: 'Sunrise', sunset: 'Sunset', daylight: 'Daylight', sunshine: 'Sunshine', moon: 'Moon', ...props.labels }))
const current = computed(() => (props.now === null ? new Date() : toDate(props.now)))

// Fraction of the day arc already passed (0 before sunrise, 1 after sunset)
const progress = computed(() => {
  if (!props.sunrise || !props.sunset) return null
  const rise = toDate(props.sunrise).getTime()
  const set = toDate(props.sunset).getTime()
  if (!(set > rise)) return null
  return Math.min(1, Math.max(0, (current.value.getTime() - rise) / (set - rise)))
})
const sun = computed(() => {
  if (progress.value === null) return null
  const angle = Math.PI * (1 - progress.value)
  return { x: 50 + 40 * Math.cos(angle), y: 50 - 40 * Math.sin(angle) }
})
const daylight = computed(() => {
  if (props.daylightSeconds !== null) return props.daylightSeconds
  if (!props.sunrise || !props.sunset) return null
  return (toDate(props.sunset).getTime() - toDate(props.sunrise).getTime()) / 1000
})

const SYNODIC = SYNODIC_MONTH
const moon = computed(() => {
  const age = moonAge(current.value)
  const index = Math.round((age / SYNODIC) * 8) % 8
  const illumination = (1 - Math.cos((2 * Math.PI * age) / SYNODIC)) / 2
  return { index, name: props.moonPhases[index] ?? '', illumination, waxing: age < SYNODIC / 2 }
})
// Lit part of the moon disc: outer semicircle plus terminator ellipse
const moonPath = computed(() => {
  const r = 10
  const k = 1 - 2 * moon.value.illumination // terminator x-radius factor
  const sweepOuter = moon.value.waxing ? 1 : 0
  const sweepInner = k > 0 === moon.value.waxing ? 0 : 1
  return `M 12 2 A ${r} ${r} 0 0 ${sweepOuter} 12 22 A ${Math.abs(k) * r} ${r} 0 0 ${sweepInner} 12 2 Z`
})
const time = (v: string | null) => (v ? formatTime(v, 'time', props.locale, props.timeZone) : '–')
</script>

<template>
  <section class="sun">
    <svg viewBox="0 0 100 58" class="sun__arc" role="img" :aria-label="`${t.sunrise} ${time(sunrise)}, ${t.sunset} ${time(sunset)}`">
      <path d="M 10 50 A 40 40 0 0 1 90 50" class="sun__path" />
      <line x1="4" y1="50" x2="96" y2="50" class="sun__horizon" />
      <circle v-if="sun" :cx="sun.x" :cy="sun.y" r="4" class="sun__disc" data-testid="sun-position" />
    </svg>
    <dl class="sun__facts">
      <div>
        <dt>{{ t.sunrise }}</dt>
        <dd>{{ time(sunrise) }}</dd>
      </div>
      <div>
        <dt>{{ t.sunset }}</dt>
        <dd>{{ time(sunset) }}</dd>
      </div>
      <div>
        <dt>{{ t.daylight }}</dt>
        <dd>{{ formatDuration(daylight) }}</dd>
      </div>
      <div v-if="sunshineSeconds !== null">
        <dt>{{ t.sunshine }}</dt>
        <dd>{{ formatDuration(sunshineSeconds) }}</dd>
      </div>
      <div v-if="showMoon" class="sun__moon">
        <dt>{{ t.moon }}</dt>
        <dd>
          <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">
            <circle cx="12" cy="12" r="10" class="sun__moon-dark" />
            <path :d="moonPath" class="sun__moon-lit" />
          </svg>
          <span data-testid="moon-phase">{{ moon.name }}</span>
        </dd>
      </div>
    </dl>
  </section>
</template>

<style scoped>
.sun {
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.sun__arc {
  display: block;
  width: 100%;
  max-width: 260px;
  margin: 0 auto;
}
.sun__path {
  fill: none;
  stroke: rgba(var(--v-theme-warning, 251, 140, 0), 0.6);
  stroke-width: 1;
  stroke-dasharray: 2 2;
}
.sun__horizon {
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.3);
  stroke-width: 0.75;
}
.sun__disc {
  fill: rgb(var(--v-theme-warning, 251, 140, 0));
}
.sun__facts {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(110px, 1fr));
  gap: 6px 12px;
  margin: 8px 0 0;
  font-variant-numeric: tabular-nums;
}
.sun__facts dt {
  font-size: 0.75rem;
  opacity: 0.6;
}
.sun__facts dd {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 0;
}
.sun__moon-dark {
  fill: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.15);
}
.sun__moon-lit {
  fill: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.7);
}
</style>
