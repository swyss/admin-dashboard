<script setup lang="ts">
import type { CalendarEvent, Plant, PlantCreate, TodoItem } from '@app/api'
import {
  CalendarView,
  PlantCard,
  TodoList,
  WeatherCard,
  WindCompass,
  type CalendarEventInput,
  type CalendarViewMode,
} from '@app/components'
import { errorMessage, useAuthStore, usePolling } from '@app/core'
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import PlantDialog from '../components/PlantDialog.vue'
import { useHomeStore } from '../store'

const { t, tm, locale } = useI18n()
const store = useHomeStore()
const auth = useAuthStore()
const readonly = computed(() => !auth.isAdmin)
const intlLocale = computed(() => (locale.value === 'de' ? 'de-CH' : 'en'))

// -----------------------------------------------------------------------------
// Provider status
// -----------------------------------------------------------------------------
const providerChip = computed(() => {
  const s = store.status
  if (!s) return null
  if (s.provider === 'demo') return { color: 'info', icon: 'mdi-flask-outline', text: t('home.provider.demo'), title: s.message }
  if (!s.connected) return { color: 'error', icon: 'mdi-home-alert', text: t('home.provider.disconnected'), title: s.message }
  return { color: 'success', icon: 'mdi-home-assistant', text: `${t('home.provider.homeassistant')} ${s.version ?? ''}`, title: s.location }
})

// -----------------------------------------------------------------------------
// Calendar
// -----------------------------------------------------------------------------
const focus = ref(new Date())
const view = ref<CalendarViewMode>('month')
const selectedEvent = ref<CalendarEvent | null>(null)
const calendarLabels = computed(() => tm('home.calendar') as Record<string, string>)

function onRange(range: { start: Date; end: Date }): void {
  void store.loadEvents(range.start, range.end)
}
function onEventClick(event: CalendarEventInput): void {
  selectedEvent.value = store.events.find((e) => e.id === event.id) ?? null
}
const eventFmt = computed(() => new Intl.DateTimeFormat(intlLocale.value, { dateStyle: 'full', timeStyle: 'short' }))
const dateFmt = computed(() => new Intl.DateTimeFormat(intlLocale.value, { dateStyle: 'full' }))
const calendarName = (id: string) => store.calendars.find((c) => c.id === id)?.name ?? id

// -----------------------------------------------------------------------------
// Todo
// -----------------------------------------------------------------------------
const activeList = ref<string | null>(null)
watch(
  () => store.lists,
  (lists) => {
    if (!activeList.value || !lists.some((l) => l.id === activeList.value)) activeList.value = lists[0]?.id ?? null
  },
)
const todoLabels = computed(() => tm('home.todo') as Record<string, string>)
const actionError = ref<string | null>(null)

async function guarded(task: () => Promise<unknown>): Promise<void> {
  try {
    await task()
  } catch (err) {
    actionError.value = errorMessage(err)
  }
}

// -----------------------------------------------------------------------------
// Plants
// -----------------------------------------------------------------------------
const dialog = ref(false)
const editing = ref<Plant | null>(null)
const plantLabels = computed(() => tm('home.plants.card') as Record<string, string>)

function openPlant(plant: Plant | null): void {
  editing.value = plant
  dialog.value = true
}
async function onSave(data: PlantCreate, id: number | undefined, done: (error?: string) => void): Promise<void> {
  try {
    await store.savePlant(data, id)
    done()
  } catch (err) {
    done(errorMessage(err))
  }
}

// -----------------------------------------------------------------------------
// Weather
// -----------------------------------------------------------------------------
const weatherLabels = computed(() => tm('home.weather') as Record<string, string>)
const conditionLabels = computed(() => tm('home.weather.conditions') as Record<string, string>)

// -----------------------------------------------------------------------------
// Lifecycle & polling (pauses while the tab is hidden)
// -----------------------------------------------------------------------------
// Each poller also performs the initial load on mount
usePolling(() => store.loadTodo(), 60_000)
usePolling(() => store.loadPlants(), 5 * 60_000)
usePolling(() => store.loadWeather(), 10 * 60_000)
onMounted(() => {
  // Events are loaded by the calendar's range-change event
  void store.loadStatus()
  void store.loadCalendarsOnce()
})
</script>

<template>
  <v-container fluid class="pa-4 pa-md-6">
    <div class="d-flex align-center flex-wrap ga-3 mb-4">
      <h1 class="text-headline-small">{{ t('home.title') }}</h1>
      <v-chip v-if="providerChip" :color="providerChip.color" :prepend-icon="providerChip.icon" :title="providerChip.title ?? undefined" size="small" variant="tonal" data-testid="home-provider">
        {{ providerChip.text }}
      </v-chip>
      <v-chip v-if="readonly" size="small" variant="outlined" prepend-icon="mdi-eye">{{ t('home.readonlyHint') }}</v-chip>
      <v-spacer />
      <v-btn prepend-icon="mdi-refresh" variant="text" @click="store.loadAll()">{{ t('home.reload') }}</v-btn>
    </div>

    <v-row density="compact">
      <!-- Left column: weather + todo ----------------------------------------->
      <v-col cols="12" lg="4">
        <v-card border flat class="mb-2" data-testid="home-weather">
          <v-card-title>{{ t('home.weather.title') }}</v-card-title>
          <v-card-text>
            <v-alert v-if="store.errors.weather" type="warning" variant="tonal" density="compact" :title="t('home.sectionError')" :text="store.errors.weather" />
            <WeatherCard
              v-else-if="store.weather"
              :weather="store.weather"
              :locale="intlLocale"
              :hours="12"
              :labels="weatherLabels"
              :condition-labels="conditionLabels"
            />
            <v-skeleton-loader v-else type="article" />
            <div v-if="store.weather?.windBearing != null" class="d-flex justify-center mt-4">
              <WindCompass
                :bearing="store.weather.windBearing"
                :speed="store.weather.windSpeed ?? null"
                :unit="store.weather.windSpeedUnit ?? 'km/h'"
                :size="140"
                :locale="intlLocale"
                :points="locale === 'de' ? ['N', 'NO', 'O', 'SO', 'S', 'SW', 'W', 'NW'] : undefined"
              />
            </div>
          </v-card-text>
        </v-card>

        <v-card border flat data-testid="home-todo">
          <v-card-title>{{ t('home.todo.title') }}</v-card-title>
          <v-tabs v-model="activeList" density="compact" color="primary">
            <v-tab v-for="l in store.lists" :key="l.id" :value="l.id">
              {{ l.name }}
              <v-badge v-if="l.openCount" :content="l.openCount" color="primary" inline />
            </v-tab>
          </v-tabs>
          <v-card-text>
            <v-alert v-if="store.errors.todo" type="warning" variant="tonal" density="compact" :title="t('home.sectionError')" :text="store.errors.todo" />
            <TodoList
              v-else-if="activeList"
              :items="store.items[activeList] ?? []"
              :readonly="readonly"
              :loading="store.loading.todo"
              :pending="store.pending"
              :locale="intlLocale"
              :labels="todoLabels"
              @add="(i) => guarded(() => store.addTodo(activeList!, i.summary, i.due))"
              @toggle="(i) => guarded(() => store.toggleTodo(i as TodoItem))"
              @remove="(i) => guarded(() => store.removeTodo(i as TodoItem))"
            />
          </v-card-text>
        </v-card>
      </v-col>

      <!-- Calendar ---------------------------------------------------------------->
      <v-col cols="12" lg="8">
        <v-card border flat class="h-100" data-testid="home-calendar">
          <v-card-item>
            <v-card-title>{{ t('home.calendar.title') }}</v-card-title>
            <template #append>
              <div class="d-flex flex-wrap ga-1">
                <v-chip
                  v-for="c in store.calendars"
                  :key="c.id"
                  size="small"
                  :color="c.color"
                  :variant="store.hiddenCalendars.includes(c.id) ? 'outlined' : 'flat'"
                  :prepend-icon="store.hiddenCalendars.includes(c.id) ? 'mdi-eye-off' : 'mdi-check'"
                  @click="store.toggleCalendar(c.id)"
                >
                  {{ c.name }}
                </v-chip>
              </div>
            </template>
          </v-card-item>
          <v-card-text>
            <v-alert v-if="store.errors.calendar" type="warning" variant="tonal" density="compact" class="mb-2" :title="t('home.sectionError')" :text="store.errors.calendar" />
            <CalendarView
              v-model="focus"
              v-model:view="view"
              :events="store.visibleEvents"
              :locale="intlLocale"
              :loading="store.loading.calendar"
              :labels="calendarLabels"
              :height="600"
              @range-change="onRange"
              @event-click="onEventClick"
            />
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <!-- Plants ------------------------------------------------------------------>
    <div class="d-flex align-center flex-wrap ga-3 mt-6 mb-2">
      <h2 class="text-title-large">{{ t('home.plants.title') }}</h2>
      <v-chip v-if="store.plants.length" size="small" variant="tonal" :color="store.plantSummary.thirsty ? 'warning' : 'success'">
        {{ t('home.plants.summary', store.plantSummary) }}
      </v-chip>
      <v-spacer />
      <v-btn v-if="!readonly" prepend-icon="mdi-plus" color="primary" variant="tonal" data-testid="plant-add" @click="openPlant(null)">
        {{ t('home.plants.add') }}
      </v-btn>
    </div>
    <v-alert v-if="store.errors.plants" type="warning" variant="tonal" density="compact" :title="t('home.sectionError')" :text="store.errors.plants" />
    <v-row density="compact" data-testid="plant-grid">
      <v-col v-for="p in store.plants" :key="p.id" cols="12" sm="6" md="4" xl="3">
        <PlantCard
          :plant="p"
          :readonly="readonly"
          :busy="store.pending.includes(`plant:${p.id}`)"
          :labels="plantLabels"
          @water="guarded(() => store.water(p))"
          @fertilize="guarded(() => store.fertilize(p))"
          @edit="openPlant(p)"
        />
      </v-col>
      <v-col v-if="!store.loading.plants && store.plants.length === 0" cols="12">
        <v-empty-state icon="mdi-sprout-outline" :title="t('home.plants.empty')" />
      </v-col>
    </v-row>

    <PlantDialog v-model="dialog" :plant="editing" @save="onSave" @delete="(p) => guarded(() => store.deletePlant(p.id))" />

    <!-- Event details -->
    <v-dialog :model-value="!!selectedEvent" max-width="440" @update:model-value="selectedEvent = null">
      <v-card v-if="selectedEvent" :title="selectedEvent.title" :subtitle="calendarName(selectedEvent.calendarId)">
        <v-card-text class="d-flex flex-column ga-2">
          <div>
            <v-icon icon="mdi-clock-outline" size="small" />
            {{ selectedEvent.allDay ? dateFmt.format(new Date(selectedEvent.start)) : eventFmt.format(new Date(selectedEvent.start)) }}
          </div>
          <div v-if="selectedEvent.location"><v-icon icon="mdi-map-marker-outline" size="small" /> {{ selectedEvent.location }}</div>
          <div v-if="selectedEvent.description" class="text-body-medium">{{ selectedEvent.description }}</div>
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn @click="selectedEvent = null">{{ t('home.calendar.close') }}</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <v-snackbar :model-value="!!actionError" color="error" timeout="5000" @update:model-value="actionError = null">{{ actionError }}</v-snackbar>
  </v-container>
</template>
