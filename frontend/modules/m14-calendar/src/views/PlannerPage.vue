<script setup lang="ts">
import { API_PREFIX, type CalendarEventData } from '@app/api'
import {
  describeRecurrence,
  draftFromEvent,
  DueTodoList,
  EventCard,
  EventEditor,
  MiniCalendar,
  newDraft,
  planRange,
  PlannerCalendar,
  TodoQuickAdd,
  dayKey,
  type PlannerEvent,
  type PlannerEventDraft,
  type PlannerEventPayload,
  type PlannerTodo,
  type PlannerView,
  type TodoQuickAddValue,
} from '@app/components'
import { safeStorage, useAuthStore } from '@app/core'
import { RepoBar } from '@app/repos'
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useDisplay } from 'vuetify'
import messages from '../locales'
import { useCalendarStore } from '../store'

type Messages = (typeof messages)['de']
const VIEW_KEY = 'calendar.view'
const VIEWS: PlannerView[] = ['month', 'week', 'day', 'agenda']

const { t, tm, locale } = useI18n()
const L = computed(() => tm('calendar') as unknown as Messages)
const store = useCalendarStore()
const auth = useAuthStore()
const { mdAndUp } = useDisplay()
const editable = computed(() => auth.canOperate)
const intlLocale = computed(() => (locale.value === 'de' ? 'de-CH' : 'en'))

const storedView = safeStorage.get(VIEW_KEY) as PlannerView | null
const view = ref<PlannerView>(storedView && VIEWS.includes(storedView) ? storedView : mdAndUp.value ? 'month' : 'agenda')
watch(view, (v) => safeStorage.set(VIEW_KEY, v))
const focus = ref(new Date())

onMounted(() => void store.loadLists())

// Always load at least the month around the focus: the mini calendar shows its markers
function loadRange(r: { start: Date; end: Date }): void {
  const month = planRange(focus.value, 'month', 1)
  const start = r.start < month.start ? r.start : month.start
  const end = r.end > month.end ? r.end : month.end
  const current = store.range
  if (current && current.start.getTime() === start.getTime() && current.end.getTime() === end.getTime()) return
  void store.load(start, end)
}

const sourceName = (id: string) => L.value.sourceNames[id] ?? id
const exportUrl = `${API_PREFIX}/calendar/export.ics`

// -----------------------------------------------------------------------------
// Details, editing and deleting
// -----------------------------------------------------------------------------
const selected = ref<PlannerEvent | null>(null)
const selectedData = ref<CalendarEventData | null>(null)
const detailsOpen = ref(false)
const editorOpen = ref(false)
const editingId = ref<string | null>(null)
const draft = ref<PlannerEventDraft>(newDraft(new Date()))
const deleteOpen = ref(false)

const recurrenceText = computed(() =>
  selectedData.value?.repeat ? describeRecurrence(selectedData.value.repeat, intlLocale.value, L.value.recurrence, L.value.recurrence.units) : '',
)
// Occurrence ids look like "<eventId>@<start>"
const occurrenceDay = computed(() => (selected.value ? String(selected.value.start).slice(0, 10) : undefined))

async function openEvent(event: PlannerEvent): Promise<void> {
  selected.value = event
  selectedData.value = null
  detailsOpen.value = true
  const occ = store.occurrence(event.id)
  if (occ?.source === 'calendar') {
    try {
      selectedData.value = await store.getEvent(occ.eventId)
    } catch {
      // Details stay available from the occurrence itself
    }
  }
}

function openCreate(start: Date = new Date(), allDay = false): void {
  if (!editable.value) return
  const now = new Date()
  // Month cells and "new" without a slot: today's next full hour on that day
  const at = allDay && view.value === 'month' ? new Date(start.getFullYear(), start.getMonth(), start.getDate(), Math.min(now.getHours() + 1, 22)) : start
  editingId.value = null
  selectedData.value = null
  draft.value = newDraft(at, false)
  editorOpen.value = true
}

function openEdit(): void {
  if (!selectedData.value) return
  editingId.value = selectedData.value.id
  draft.value = draftFromEvent({ ...selectedData.value, id: selectedData.value.id })
  detailsOpen.value = false
  editorOpen.value = true
}

async function save(payload: PlannerEventPayload): Promise<void> {
  const ok = editingId.value
    ? await store.updateEvent(editingId.value, payload, selectedData.value?.exdates ?? [])
    : await store.createEvent(payload)
  if (ok) editorOpen.value = false
}

function askDelete(): void {
  detailsOpen.value = false
  editorOpen.value = false
  deleteOpen.value = true
}

async function remove(onlyOccurrence: boolean): Promise<void> {
  deleteOpen.value = false
  const id = selectedData.value?.id
  if (id) await store.deleteEvent(id, onlyOccurrence ? occurrenceDay.value : undefined)
}

// -----------------------------------------------------------------------------
// Todos
// -----------------------------------------------------------------------------
const toggleTodo = (todo: PlannerTodo, done: boolean) => void store.toggleTodo(todo.id, done)
const addTodo = (value: TodoQuickAddValue) => void store.addTodo(value)
function showTodo(todo: PlannerTodo): void {
  const [y, m, d] = todo.due.split('-').map(Number)
  focus.value = new Date(y!, m! - 1, d!)
  if (view.value === 'agenda') return
  view.value = 'day'
}
</script>

<template>
  <v-container fluid class="pa-4 pa-md-6">
    <div class="d-flex flex-wrap align-center ga-3 mb-4">
      <h1 class="text-headline-small">{{ t('calendar.title') }}</h1>
      <v-chip v-if="!editable" size="small" variant="outlined" prepend-icon="mdi-eye">{{ t('calendar.readonlyHint') }}</v-chip>
      <v-spacer />
      <v-btn v-if="editable" color="primary" prepend-icon="mdi-calendar-plus" data-testid="event-new" @click="openCreate()">{{ t('calendar.newEvent') }}</v-btn>
      <v-btn :href="exportUrl" download="kalender.ics" variant="text" prepend-icon="mdi-calendar-export" :title="t('calendar.exportHint')" data-testid="calendar-export">
        {{ t('calendar.export') }}
      </v-btn>
      <v-btn prepend-icon="mdi-refresh" variant="text" :loading="store.loading" @click="store.load()">{{ t('calendar.reload') }}</v-btn>
    </div>

    <RepoBar repo-key="calendar" ns="calendar" @synced="store.load()" />
    <v-alert v-if="store.error" type="warning" variant="tonal" class="mb-4" closable :text="store.error" @click:close="store.error = null" />
    <v-alert
      v-for="s in store.unavailable"
      :key="s.id"
      type="info"
      variant="tonal"
      density="compact"
      class="mb-3"
      :text="t('calendar.sourceUnavailable', { name: sourceName(s.id), message: s.message ?? '' })"
    />

    <v-row density="compact">
      <v-col cols="12" md="4" lg="3" class="d-flex flex-column ga-3">
        <v-card border flat class="pa-3">
          <MiniCalendar
            v-model="focus"
            :event-days="store.eventDays"
            :todo-days="store.todoDays"
            :locale="intlLocale"
            :labels="L.mini"
            class="mx-auto"
          />
        </v-card>

        <v-card border flat>
          <v-card-title class="text-subtitle-1">{{ t('calendar.sources') }}</v-card-title>
          <v-card-text class="pt-0">
            <v-checkbox
              v-for="s in store.sources"
              :key="s.id"
              :model-value="!store.hidden.includes(s.id)"
              :color="s.color"
              density="compact"
              hide-details
              :data-testid="`source-${s.id}`"
              @update:model-value="store.toggleSource(s.id, !!$event)"
            >
              <template #label>
                <span class="d-flex align-center ga-2">
                  <span class="source-dot" :class="`bg-${s.color}`" />
                  {{ sourceName(s.id) }}
                  <v-icon v-if="s.readonly" icon="mdi-lock-outline" size="14" />
                  <v-icon v-if="!s.available" icon="mdi-alert-circle-outline" size="14" color="warning" />
                </span>
              </template>
            </v-checkbox>
          </v-card-text>
        </v-card>

        <v-card v-if="!store.hidden.includes('tasks')" border flat>
          <v-card-title class="text-subtitle-1">{{ t('calendar.due') }}</v-card-title>
          <v-card-text class="pt-0 d-flex flex-column ga-3">
            <DueTodoList
              :todos="store.todos"
              :locale="intlLocale"
              :readonly="!editable"
              :pending="store.pendingTodos"
              :labels="L.todos"
              @toggle="toggleTodo"
              @select="showTodo"
            />
            <template v-if="editable">
              <v-divider />
              <TodoQuickAdd
                v-if="store.lists.length"
                :lists="store.lists"
                :due="dayKey(focus)"
                :busy="store.busy"
                :labels="L.quickAdd"
                @add="addTodo"
              />
              <p v-else class="text-body-small text-medium-emphasis">{{ t('calendar.noLists') }}</p>
            </template>
          </v-card-text>
        </v-card>
      </v-col>

      <v-col cols="12" md="8" lg="9">
        <v-card border flat class="pa-3">
          <PlannerCalendar
            v-model="focus"
            v-model:view="view"
            :events="store.events"
            :todos="store.todos"
            :show-todos="!store.hidden.includes('tasks')"
            :readonly="!editable"
            :loading="store.loading"
            :locale="intlLocale"
            :labels="L.planner"
            :height="mdAndUp ? 640 : 520"
            @range-change="loadRange"
            @event-click="openEvent"
            @todo-toggle="toggleTodo"
            @create="openCreate"
          />
        </v-card>
      </v-col>
    </v-row>

    <!-- Details -------------------------------------------------------------->
    <v-dialog v-model="detailsOpen" max-width="480">
      <EventCard
        v-if="selected"
        :event="selected"
        :locale="intlLocale"
        :recurrence="recurrenceText"
        :source-name="sourceName(selected.source ?? 'calendar')"
        :can-edit="editable && !!selectedData"
        :labels="L.card"
        @edit="openEdit"
        @delete="askDelete"
        @close="detailsOpen = false"
      />
    </v-dialog>

    <!-- Editor --------------------------------------------------------------->
    <v-dialog v-model="editorOpen" max-width="640" persistent scrollable>
      <v-card>
        <v-card-title>{{ editingId ? t('calendar.editEvent') : t('calendar.newEvent') }}</v-card-title>
        <v-card-text>
          <v-alert v-if="editingId && selectedData?.repeat" type="info" variant="tonal" density="compact" class="mb-3" :text="t('calendar.seriesHint')" />
          <EventEditor
            v-model="draft"
            :busy="store.busy"
            :can-delete="!!editingId"
            :locale="intlLocale"
            :labels="L.editor"
            :recurrence-labels="L.recurrence"
            @submit="save"
            @cancel="editorOpen = false"
            @delete="askDelete"
          />
        </v-card-text>
      </v-card>
    </v-dialog>

    <!-- Delete --------------------------------------------------------------->
    <v-dialog v-model="deleteOpen" max-width="440">
      <v-card :title="t('calendar.deleteTitle')">
        <v-card-text v-if="selectedData?.repeat">{{ t('calendar.deleteSeries', { title: selectedData.title }) }}</v-card-text>
        <v-card-text v-else>{{ t('calendar.deleteConfirm', { title: selectedData?.title ?? '' }) }}</v-card-text>
        <v-card-actions class="flex-wrap">
          <v-spacer />
          <v-btn variant="text" @click="deleteOpen = false">{{ t('calendar.cancel') }}</v-btn>
          <template v-if="selectedData?.repeat">
            <v-btn color="error" variant="text" :disabled="!occurrenceDay" data-testid="delete-one" @click="remove(true)">{{ t('calendar.deleteOne') }}</v-btn>
            <v-btn color="error" variant="tonal" data-testid="delete-all" @click="remove(false)">{{ t('calendar.deleteAll') }}</v-btn>
          </template>
          <v-btn v-else color="error" variant="tonal" data-testid="delete-confirm" @click="remove(false)">{{ t('calendar.delete') }}</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </v-container>
</template>

<style scoped>
.source-dot {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 3px;
}
</style>
