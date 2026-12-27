<script setup lang="ts">
import { computed } from 'vue'
import type { PlannerEvent } from '../types'
import { addDays, sameDay } from '../utils/calendar-grid'
import { resolveColor } from '../utils/color'
import { parseMoment } from '../utils/planner'

/** Read-only details of an appointment with edit/delete actions. */
const props = withDefaults(
  defineProps<{
    event: PlannerEvent
    locale?: string
    /** e.g. "weekly on Mo, We" */
    recurrence?: string
    /** Name of the calendar the event comes from */
    sourceName?: string
    canEdit?: boolean
    labels?: Partial<{ allDay: string; edit: string; delete: string; close: string; readonly: string; recurring: string }>
  }>(),
  { locale: undefined, recurrence: '', sourceName: '', canEdit: false, labels: () => ({}) },
)
const emit = defineEmits<{ edit: []; delete: []; close: [] }>()

const t = computed(() => ({
  allDay: 'All day',
  edit: 'Edit',
  delete: 'Delete',
  close: 'Close',
  readonly: 'Read-only',
  recurring: 'Recurring',
  ...props.labels,
}))
const start = computed(() => parseMoment(props.event.start))
const end = computed(() => parseMoment(props.event.end))
const editable = computed(() => props.canEdit && !props.event.readonly)

const when = computed(() => {
  const dateFmt = new Intl.DateTimeFormat(props.locale, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })
  const timeFmt = new Intl.DateTimeFormat(props.locale, { hour: '2-digit', minute: '2-digit' })
  if (props.event.allDay) {
    const last = addDays(end.value, -1)
    return sameDay(start.value, last)
      ? `${dateFmt.format(start.value)} · ${t.value.allDay}`
      : `${dateFmt.format(start.value)} – ${dateFmt.format(last)}`
  }
  if (sameDay(start.value, end.value)) return `${dateFmt.format(start.value)} · ${timeFmt.format(start.value)} – ${timeFmt.format(end.value)}`
  return `${dateFmt.format(start.value)} ${timeFmt.format(start.value)} – ${dateFmt.format(end.value)} ${timeFmt.format(end.value)}`
})
</script>

<template>
  <v-card class="ec" border flat :style="{ '--ev': resolveColor(event.color || 'primary') }" data-testid="event-card">
    <v-card-item>
      <template #prepend><span class="ec__dot" /></template>
      <v-card-title class="ec__title">{{ event.title }}</v-card-title>
      <v-card-subtitle class="ec__when">{{ when }}</v-card-subtitle>
      <template #append>
        <v-btn icon="mdi-close" size="small" variant="text" :aria-label="t.close" @click="emit('close')" />
      </template>
    </v-card-item>
    <v-card-text class="ec__body">
      <div v-if="event.location" class="ec__row"><v-icon icon="mdi-map-marker-outline" size="18" />{{ event.location }}</div>
      <div v-if="event.recurring || recurrence" class="ec__row"><v-icon icon="mdi-repeat" size="18" />{{ recurrence || t.recurring }}</div>
      <div v-if="sourceName || event.readonly" class="ec__row">
        <v-icon :icon="event.readonly ? 'mdi-lock-outline' : 'mdi-calendar-outline'" size="18" />
        {{ sourceName }}<span v-if="event.readonly"> · {{ t.readonly }}</span>
      </div>
      <p v-if="event.description" class="ec__desc">{{ event.description }}</p>
    </v-card-text>
    <v-card-actions v-if="editable">
      <v-spacer />
      <v-btn color="error" variant="text" prepend-icon="mdi-delete-outline" data-testid="event-card-delete" @click="emit('delete')">{{ t.delete }}</v-btn>
      <v-btn color="primary" variant="tonal" prepend-icon="mdi-pencil-outline" data-testid="event-card-edit" @click="emit('edit')">{{ t.edit }}</v-btn>
    </v-card-actions>
  </v-card>
</template>

<style scoped>
.ec__dot {
  display: inline-block;
  width: 14px;
  height: 14px;
  border-radius: 4px;
  background: var(--ev);
}
.ec__title {
  white-space: normal;
  line-height: 1.3;
}
.ec__when {
  white-space: normal;
}
.ec__body {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.ec__row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.ec__desc {
  white-space: pre-wrap;
  margin: 4px 0 0;
  opacity: 0.85;
}
</style>
