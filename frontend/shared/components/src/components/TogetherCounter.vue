<script setup lang="ts">
import { computed } from 'vue'
import { formatTime, parseDay } from '../utils/format'
import { formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    partnerA: string
    partnerB: string
    /** YYYY-MM-DD */
    since: string
    /** Reference day (default: today), YYYY-MM-DD */
    today?: string | null
    locale?: string
    labels?: Partial<{ together: string; days: string; years: string; months: string; anniversary: string; inDays: string; milestone: string }>
  }>(),
  { today: null, locale: undefined, labels: () => ({}) },
)

const t = computed(() => ({
  together: 'together since',
  days: 'days',
  years: 'years',
  months: 'months',
  anniversary: 'Next anniversary',
  inDays: 'in {n} days',
  milestone: 'Next milestone',
  ...props.labels,
}))
const DAY = 86_400_000
const refDay = computed(() => (props.today ? parseDay(props.today) : new Date(new Date().setHours(0, 0, 0, 0))))
const start = computed(() => parseDay(props.since))
const days = computed(() => Math.round((refDay.value.getTime() - start.value.getTime()) / DAY))

function shiftYear(d: Date, year: number): Date {
  // 29 February -> 28 February in non-leap years
  const leap = new Date(year, 1, 29).getMonth() === 1
  return d.getMonth() === 1 && d.getDate() === 29 && !leap ? new Date(year, 1, 28) : new Date(year, d.getMonth(), d.getDate())
}
const parts = computed(() => {
  const s = start.value
  const r = refDay.value
  let years = r.getFullYear() - s.getFullYear()
  if (shiftYear(s, r.getFullYear()) > r) years--
  const anchor = shiftYear(s, s.getFullYear() + years)
  let months = (r.getFullYear() - anchor.getFullYear()) * 12 + r.getMonth() - anchor.getMonth()
  if (r.getDate() < anchor.getDate()) months--
  return { years: Math.max(0, years), months: Math.max(0, months) }
})
const anniversary = computed(() => {
  let next = shiftYear(start.value, refDay.value.getFullYear())
  if (next < refDay.value) next = shiftYear(start.value, refDay.value.getFullYear() + 1)
  return { date: next, inDays: Math.round((next.getTime() - refDay.value.getTime()) / DAY), count: next.getFullYear() - start.value.getFullYear() }
})
const milestone = computed(() => {
  const target = (Math.floor(days.value / 1000) + 1) * 1000
  return { days: target, date: new Date(start.value.getTime() + target * DAY) }
})
</script>

<template>
  <section class="together" :aria-label="`${partnerA} & ${partnerB}`">
    <div class="together__names">{{ partnerA }} &amp; {{ partnerB }}</div>
    <div class="together__days" data-testid="together-days">
      {{ formatNumber(days, 0, locale) }} <span>{{ t.days }}</span>
    </div>
    <div class="together__since">
      {{ t.together }} {{ formatTime(since, 'day', locale) }} · {{ parts.years }} {{ t.years }}, {{ parts.months }} {{ t.months }}
    </div>
    <dl class="together__facts">
      <div>
        <dt>{{ t.anniversary }} ({{ anniversary.count }})</dt>
        <dd>{{ formatTime(anniversary.date, 'day', locale) }} · {{ t.inDays.replace('{n}', String(anniversary.inDays)) }}</dd>
      </div>
      <div>
        <dt>{{ t.milestone }}</dt>
        <dd>{{ formatNumber(milestone.days, 0, locale) }} {{ t.days }} · {{ formatTime(milestone.date, 'day', locale) }}</dd>
      </div>
    </dl>
  </section>
</template>

<style scoped>
.together {
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-variant-numeric: tabular-nums;
}
.together__names {
  font-size: 0.875rem;
  opacity: 0.7;
}
.together__days {
  font-size: 2.25rem;
  font-weight: 600;
  line-height: 1.15;
}
.together__days span {
  font-size: 1rem;
  font-weight: 400;
  opacity: 0.6;
}
.together__since {
  font-size: 0.8125rem;
  opacity: 0.7;
}
.together__facts {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
  gap: 8px 16px;
  margin: 12px 0 0;
}
.together__facts dt {
  font-size: 0.75rem;
  opacity: 0.6;
}
.together__facts dd {
  margin: 0;
  font-size: 0.875rem;
}
</style>
