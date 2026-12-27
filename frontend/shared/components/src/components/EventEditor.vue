<script setup lang="ts">
import { computed, watch } from 'vue'
import type { PlannerEventDraft, PlannerEventPayload } from '../types'
import { addDays, dayKey } from '../utils/calendar-grid'
import { resolveColor } from '../utils/color'
import { draftToPayload, parseMoment, timeKey, validateDraft, type DraftError, type RecurrencePickerLabels } from '../utils/planner'
import RecurrencePicker from './RecurrencePicker.vue'

/** Form for an appointment: title, all-day or time range, place, colour, notes and repeat rule. */
const props = withDefaults(
  defineProps<{
    busy?: boolean
    readonly?: boolean
    /** Show the delete button (existing appointment) */
    canDelete?: boolean
    colors?: string[]
    locale?: string
    labels?: Partial<{
      title: string
      allDay: string
      start: string
      end: string
      startTime: string
      endTime: string
      location: string
      description: string
      color: string
      noColor: string
      save: string
      cancel: string
      delete: string
      errors: Record<Exclude<DraftError, null>, string>
    }>
    /** Labels passed through to RecurrencePicker */
    recurrenceLabels?: Partial<RecurrencePickerLabels>
  }>(),
  {
    busy: false,
    readonly: false,
    canDelete: false,
    colors: () => ['primary', '#43a047', '#fb8c00', '#e53935', '#8e24aa', '#00897b', '#6d4c41'],
    locale: undefined,
    labels: () => ({}),
    recurrenceLabels: undefined,
  },
)
const emit = defineEmits<{ submit: [payload: PlannerEventPayload]; cancel: []; delete: [] }>()
const draft = defineModel<PlannerEventDraft>({ required: true })

const t = computed(() => ({
  title: 'Title',
  allDay: 'All day',
  start: 'Start',
  end: 'End',
  startTime: 'From',
  endTime: 'To',
  location: 'Location',
  description: 'Notes',
  color: 'Colour',
  noColor: 'Default',
  save: 'Save',
  cancel: 'Cancel',
  delete: 'Delete',
  ...props.labels,
  errors: {
    title: 'Please enter a title.',
    date: 'Please enter valid dates.',
    time: 'Please enter valid times (HH:MM).',
    order: 'The end must be after the start.',
    until: 'The series cannot end before it starts.',
    weekdays: 'Choose at least one weekday.',
    ...props.labels.errors,
  },
}))

const error = computed(() => validateDraft(draft.value))
const disabled = computed(() => props.readonly || props.busy)

function set<K extends keyof PlannerEventDraft>(key: K, value: PlannerEventDraft[K]): void {
  draft.value = { ...draft.value, [key]: value }
}

// Moving the start keeps the duration
watch(
  () => [draft.value.startDate, draft.value.startTime] as const,
  ([date, time], [prevDate, prevTime]) => {
    const d = draft.value
    if (!prevDate || (date === prevDate && time === prevTime)) return
    const prev = parseMoment(prevDate)
    const next = parseMoment(date)
    if (Number.isNaN(prev.getTime()) || Number.isNaN(next.getTime())) return
    if (d.allDay) {
      const span = Math.round((parseMoment(d.endDate).getTime() - prev.getTime()) / 86_400_000)
      set('endDate', dayKey(addDays(next, Math.max(0, span))))
      return
    }
    const at = (day: string, hm: string) => {
      const [h, m] = hm.split(':').map(Number)
      const base = parseMoment(day)
      return new Date(base.getFullYear(), base.getMonth(), base.getDate(), h ?? 0, m ?? 0)
    }
    const duration = at(d.endDate, d.endTime).getTime() - at(prevDate, prevTime).getTime()
    if (!Number.isFinite(duration) || duration <= 0) return
    const end = new Date(at(date, time).getTime() + duration)
    if (Number.isNaN(end.getTime())) return
    draft.value = { ...draft.value, endDate: dayKey(end), endTime: timeKey(end) }
  },
)

function submit(): void {
  if (!error.value && !disabled.value) emit('submit', draftToPayload(draft.value))
}
</script>

<template>
  <v-form class="ee" :disabled="disabled" @submit.prevent="submit">
    <v-text-field
      :model-value="draft.title"
      :label="t.title"
      maxlength="200"
      autofocus
      density="comfortable"
      hide-details="auto"
      data-testid="event-title"
      :error-messages="error === 'title' && draft.title.length > 0 ? t.errors.title : undefined"
      @update:model-value="set('title', $event)"
    />
    <v-switch
      :model-value="draft.allDay"
      :label="t.allDay"
      color="primary"
      density="compact"
      hide-details
      inset
      data-testid="event-allday"
      @update:model-value="set('allDay', !!$event)"
    />
    <div class="ee__when">
      <v-text-field
        :model-value="draft.startDate"
        type="date"
        :label="t.start"
        density="comfortable"
        hide-details
        data-testid="event-start-date"
        @update:model-value="set('startDate', $event)"
      />
      <v-text-field
        v-if="!draft.allDay"
        :model-value="draft.startTime"
        type="time"
        step="300"
        :label="t.startTime"
        density="comfortable"
        hide-details
        data-testid="event-start-time"
        @update:model-value="set('startTime', $event)"
      />
      <v-text-field
        :model-value="draft.endDate"
        type="date"
        :min="draft.startDate"
        :label="t.end"
        density="comfortable"
        hide-details
        data-testid="event-end-date"
        @update:model-value="set('endDate', $event)"
      />
      <v-text-field
        v-if="!draft.allDay"
        :model-value="draft.endTime"
        type="time"
        step="300"
        :label="t.endTime"
        density="comfortable"
        hide-details
        data-testid="event-end-time"
        @update:model-value="set('endTime', $event)"
      />
    </div>
    <v-text-field
      :model-value="draft.location"
      :label="t.location"
      maxlength="200"
      prepend-inner-icon="mdi-map-marker-outline"
      density="comfortable"
      hide-details
      data-testid="event-location"
      @update:model-value="set('location', $event)"
    />
    <div class="ee__colors" role="radiogroup" :aria-label="t.color">
      <span class="ee__label">{{ t.color }}</span>
      <button
        v-for="c in ['', ...colors]"
        :key="c || 'default'"
        type="button"
        role="radio"
        class="ee__swatch"
        :class="{ 'ee__swatch--active': draft.color === c, 'ee__swatch--default': !c }"
        :style="{ '--sw': resolveColor(c || 'primary') }"
        :aria-checked="draft.color === c"
        :aria-label="c || t.noColor"
        :disabled="disabled"
        @click="set('color', c)"
      />
    </div>
    <RecurrencePicker
      :model-value="draft.repeat"
      :start-date="draft.startDate"
      :locale="locale"
      :disabled="disabled"
      :labels="recurrenceLabels"
      @update:model-value="set('repeat', $event)"
    />
    <v-textarea
      :model-value="draft.description"
      :label="t.description"
      rows="3"
      auto-grow
      maxlength="10000"
      density="comfortable"
      hide-details
      data-testid="event-description"
      @update:model-value="set('description', $event)"
    />
    <p v-if="error && error !== 'title'" class="ee__error" role="alert" data-testid="event-error">{{ t.errors[error] }}</p>
    <div class="ee__actions">
      <v-btn v-if="canDelete && !readonly" color="error" variant="text" prepend-icon="mdi-delete-outline" data-testid="event-delete" @click="emit('delete')">
        {{ t.delete }}
      </v-btn>
      <v-spacer />
      <v-btn variant="text" @click="emit('cancel')">{{ t.cancel }}</v-btn>
      <v-btn v-if="!readonly" type="submit" color="primary" :loading="busy" :disabled="!!error" data-testid="event-save">{{ t.save }}</v-btn>
    </div>
  </v-form>
</template>

<style scoped>
.ee {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.ee__when {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 8px;
}
.ee__colors {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}
.ee__label {
  font-size: 0.85rem;
  opacity: 0.75;
  margin-right: 4px;
}
.ee__swatch {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: var(--sw);
  border: 2px solid transparent;
  cursor: pointer;
  outline-offset: 2px;
}
.ee__swatch--default {
  background: transparent;
  border: 2px dashed var(--sw);
}
.ee__swatch--active {
  outline: 2px solid rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.ee__swatch:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
}
.ee__error {
  color: rgb(var(--v-theme-error, 176, 0, 32));
  font-size: 0.85rem;
  margin: 0;
}
.ee__actions {
  display: flex;
  align-items: center;
  gap: 8px;
}
</style>
