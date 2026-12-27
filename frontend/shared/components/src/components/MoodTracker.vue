<script setup lang="ts">
import { computed } from 'vue'
import type { MoodPoint } from '../types'
import { formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    entries: readonly MoodPoint[]
    partnerA: string
    partnerB: string
    /** Number of days shown up to today */
    days?: number
    /** Reference day YYYY-MM-DD (default: today) */
    today?: string | null
    /** Shows the check-in buttons */
    editable?: boolean
    locale?: string
    labels?: Partial<{ checkIn: string; average: string; noEntry: string }>
  }>(),
  { days: 14, today: null, editable: false, locale: undefined, labels: () => ({}) },
)
const emit = defineEmits<{ checkIn: [partner: 'a' | 'b', mood: number] }>()

const t = computed(() => ({ checkIn: 'How are you today?', average: 'Average', noEntry: 'no entry', ...props.labels }))
const MOODS = [
  { value: 1, icon: 'mdi-emoticon-cry-outline' },
  { value: 2, icon: 'mdi-emoticon-sad-outline' },
  { value: 3, icon: 'mdi-emoticon-neutral-outline' },
  { value: 4, icon: 'mdi-emoticon-happy-outline' },
  { value: 5, icon: 'mdi-emoticon-excited-outline' },
]
const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
const dates = computed(() => {
  const end = props.today ? new Date(`${props.today}T12:00:00`) : new Date()
  return Array.from({ length: props.days }, (_, i) => iso(new Date(end.getFullYear(), end.getMonth(), end.getDate() - (props.days - 1 - i))))
})
const lookup = computed(() => new Map(props.entries.map((e) => [`${e.partner}:${e.date}`, e])))
const partners = computed(() =>
  (['a', 'b'] as const).map((p) => {
    const cells = dates.value.map((d) => lookup.value.get(`${p}:${d}`) ?? null)
    const values = cells.filter((c) => c !== null).map((c) => c!.mood)
    return {
      key: p,
      name: p === 'a' ? props.partnerA : props.partnerB,
      cells,
      average: values.length ? values.reduce((a, b) => a + b, 0) / values.length : null,
      today: cells.at(-1)?.mood ?? null,
    }
  }),
)
</script>

<template>
  <section class="mood">
    <div v-for="p in partners" :key="p.key" class="mood__partner">
      <div class="mood__head">
        <strong>{{ p.name }}</strong>
        <span class="mood__avg">{{ t.average }} {{ p.average === null ? '–' : formatNumber(p.average, 1, locale) }} / 5</span>
      </div>
      <div class="mood__cells" role="img" :aria-label="`${p.name}: ${t.average} ${p.average ?? '–'}`">
        <span
          v-for="(c, i) in p.cells"
          :key="i"
          class="mood__cell"
          :class="c ? `mood__cell--${c.mood}` : 'mood__cell--none'"
          :title="`${dates[i]}: ${c ? c.mood : t.noEntry}${c?.note ? ' – ' + c.note : ''}`"
        />
      </div>
      <div v-if="editable" class="mood__checkin" role="group" :aria-label="`${p.name}: ${t.checkIn}`">
        <button
          v-for="m in MOODS"
          :key="m.value"
          type="button"
          class="mood__btn mdi"
          :class="[m.icon, { 'mood__btn--active': p.today === m.value }]"
          :aria-label="`${m.value}`"
          :aria-pressed="p.today === m.value"
          :data-testid="`mood-${p.key}-${m.value}`"
          @click="emit('checkIn', p.key, m.value)"
        />
      </div>
    </div>
  </section>
</template>

<style scoped>
.mood {
  display: flex;
  flex-direction: column;
  gap: 14px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.mood__head {
  display: flex;
  justify-content: space-between;
  font-size: 0.875rem;
}
.mood__avg {
  font-size: 0.75rem;
  opacity: 0.65;
  font-variant-numeric: tabular-nums;
}
.mood__cells {
  display: grid;
  grid-auto-columns: 1fr;
  grid-auto-flow: column;
  gap: 2px;
  margin-top: 4px;
}
.mood__cell {
  height: 16px;
  border-radius: 2px;
}
.mood__cell--none {
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.06);
}
.mood__cell--1 {
  background: rgba(var(--v-theme-error, 176, 0, 32), 0.75);
}
.mood__cell--2 {
  background: rgba(var(--v-theme-warning, 251, 140, 0), 0.7);
}
.mood__cell--3 {
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.25);
}
.mood__cell--4 {
  background: rgba(var(--v-theme-success, 76, 175, 80), 0.55);
}
.mood__cell--5 {
  background: rgb(var(--v-theme-success, 76, 175, 80));
}
.mood__checkin {
  display: flex;
  gap: 4px;
  margin-top: 6px;
}
.mood__btn {
  padding: 2px 4px;
  font-size: 22px;
  color: inherit;
  background: none;
  border: 1px solid transparent;
  border-radius: 4px;
  cursor: pointer;
  opacity: 0.5;
}
.mood__btn--active {
  border-color: rgb(var(--v-theme-primary, 25, 118, 210));
  opacity: 1;
}
</style>
