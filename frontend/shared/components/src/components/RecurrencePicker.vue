<script setup lang="ts">
import { computed } from 'vue'
import type { PlannerRecurrence, PlannerWeekday } from '../types'
import { describeRecurrence, parseMoment, RECURRENCE_LABELS_EN, WEEKDAYS, type RecurrencePickerLabels } from '../utils/planner'

type Freq = PlannerRecurrence['freq']
type EndMode = 'never' | 'until' | 'count'

/** Repeat rule editor (daily / weekly on weekdays / monthly / yearly, ending never, on a date or after n times). */
const props = withDefaults(
  defineProps<{
    /** First day of the series (YYYY-MM-DD); preselects the weekday */
    startDate?: string
    locale?: string
    disabled?: boolean
    labels?: Partial<RecurrencePickerLabels>
  }>(),
  { startDate: undefined, locale: undefined, disabled: false, labels: () => ({}) },
)
const model = defineModel<PlannerRecurrence | null>({ default: null })

const t = computed(() => ({
  repeat: 'Repeat',
  none: 'Does not repeat',
  interval: 'Every',
  weekdays: 'On',
  ends: 'Ends',
  never: 'Never',
  onDate: 'On date',
  after: 'After',
  occurrences: 'times',
  units: { daily: 'days', weekly: 'weeks', monthly: 'months', yearly: 'years' } as Record<Freq, string>,
  ...RECURRENCE_LABELS_EN,
  ...props.labels,
}))

const startWeekday = computed<PlannerWeekday>(() => {
  const d = props.startDate ? parseMoment(props.startDate) : new Date()
  return WEEKDAYS[(d.getDay() + 6) % 7]!
})

const freqItems = computed(() => [
  { value: 'none', title: t.value.none },
  ...(['daily', 'weekly', 'monthly', 'yearly'] as const).map((f) => ({ value: f, title: t.value[f] })),
])

const freq = computed({
  get: () => model.value?.freq ?? 'none',
  set: (value: Freq | 'none') => {
    if (value === 'none') model.value = null
    else
      model.value = {
        interval: model.value?.interval ?? 1,
        until: model.value?.until ?? null,
        count: model.value?.count ?? null,
        freq: value,
        weekdays: value === 'weekly' ? (model.value?.weekdays?.length ? model.value.weekdays : [startWeekday.value]) : null,
      }
  },
})

function patch(change: Partial<PlannerRecurrence>): void {
  if (model.value) model.value = { ...model.value, ...change }
}

const interval = computed({
  get: () => model.value?.interval ?? 1,
  set: (v: number | string) => patch({ interval: Math.max(1, Math.min(99, Math.round(Number(v)) || 1)) }),
})
const weekdays = computed({
  get: () => model.value?.weekdays ?? [],
  set: (v: PlannerWeekday[]) => patch({ weekdays: WEEKDAYS.filter((w) => v.includes(w)) }),
})
const endMode = computed<EndMode>({
  get: () => (model.value?.until ? 'until' : model.value?.count ? 'count' : 'never'),
  set: (mode) =>
    patch(
      mode === 'never'
        ? { until: null, count: null }
        : mode === 'until'
          ? { count: null, until: model.value?.until ?? props.startDate ?? null }
          : { until: null, count: model.value?.count ?? 10 },
    ),
})

const weekdayNames = computed(() => {
  const f = new Intl.DateTimeFormat(props.locale, { weekday: 'short' })
  return WEEKDAYS.map((w, i) => ({ value: w, title: f.format(new Date(2024, 0, 1 + i)) }))
})
const summary = computed(() => (model.value ? describeRecurrence(model.value, props.locale, t.value, t.value.units) : t.value.none))
</script>

<template>
  <div class="rp" :aria-disabled="disabled">
    <v-select
      v-model="freq"
      :items="freqItems"
      :label="t.repeat"
      :disabled="disabled"
      density="comfortable"
      hide-details
      prepend-inner-icon="mdi-repeat"
      data-testid="recurrence-freq"
    />
    <template v-if="model">
      <div class="rp__row">
        <span class="rp__label">{{ t.interval }}</span>
        <v-text-field
          v-model.number="interval"
          type="number"
          min="1"
          max="99"
          density="compact"
          hide-details
          class="rp__num"
          :disabled="disabled"
          data-testid="recurrence-interval"
        />
        <span>{{ t.units[model.freq] }}</span>
      </div>
      <div v-if="model.freq === 'weekly'" class="rp__row">
        <span class="rp__label">{{ t.weekdays }}</span>
        <v-chip-group v-model="weekdays" multiple selected-class="text-primary" :disabled="disabled" data-testid="recurrence-weekdays">
          <v-chip v-for="w in weekdayNames" :key="w.value" :value="w.value" size="small" variant="outlined" filter>{{ w.title }}</v-chip>
        </v-chip-group>
      </div>
      <div class="rp__row rp__row--top">
        <span class="rp__label">{{ t.ends }}</span>
        <v-radio-group v-model="endMode" density="compact" hide-details :disabled="disabled">
          <v-radio value="never" :label="t.never" />
          <div class="rp__inline">
            <v-radio value="until" :label="t.onDate" />
            <v-text-field
              v-if="endMode === 'until'"
              :model-value="model.until ?? ''"
              type="date"
              :min="startDate"
              density="compact"
              hide-details
              :disabled="disabled"
              data-testid="recurrence-until"
              @update:model-value="patch({ until: $event || null })"
            />
          </div>
          <div class="rp__inline">
            <v-radio value="count" :label="t.after" />
            <template v-if="endMode === 'count'">
              <v-text-field
                :model-value="model.count ?? 10"
                type="number"
                min="1"
                max="999"
                density="compact"
                hide-details
                class="rp__num"
                :disabled="disabled"
                @update:model-value="patch({ count: Math.max(1, Math.min(999, Math.round(Number($event)) || 1)) })"
              />
              <span>{{ t.occurrences }}</span>
            </template>
          </div>
        </v-radio-group>
      </div>
    </template>
    <p v-if="model" class="rp__summary" data-testid="recurrence-summary">{{ summary }}</p>
  </div>
</template>

<style scoped>
.rp {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.rp__row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.rp__row--top {
  align-items: flex-start;
}
.rp__label {
  min-width: 64px;
  font-size: 0.85rem;
  opacity: 0.75;
}
.rp__row--top .rp__label {
  padding-top: 8px;
}
.rp__num {
  max-width: 90px;
}
.rp__inline {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 40px;
}
.rp__summary {
  font-size: 0.8rem;
  opacity: 0.7;
  margin: 0;
}
</style>
