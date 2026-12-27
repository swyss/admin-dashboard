<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from 'vue'
import type { LocationResult } from '../types'
import { formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    /** Async search (e.g. the backend geocoding endpoint) */
    search: (query: string) => Promise<LocationResult[]>
    minLength?: number
    debounceMs?: number
    locale?: string
    labels?: Partial<{ placeholder: string; empty: string; error: string }>
  }>(),
  { minLength: 2, debounceMs: 300, locale: undefined, labels: () => ({}) },
)
const emit = defineEmits<{ select: [location: LocationResult] }>()

const t = { placeholder: 'Search location', empty: 'No results', error: 'Search failed', ...props.labels }
const query = ref('')
const results = ref<LocationResult[]>([])
const loading = ref(false)
const failed = ref(false)
const searched = ref(false)
let timer: ReturnType<typeof setTimeout> | null = null
let request = 0

watch(query, (value) => {
  if (timer) clearTimeout(timer)
  const text = value.trim()
  if (text.length < props.minLength) {
    results.value = []
    searched.value = false
    return
  }
  timer = setTimeout(() => void run(text), props.debounceMs)
})
onBeforeUnmount(() => timer && clearTimeout(timer))

async function run(text: string): Promise<void> {
  const id = ++request
  loading.value = true
  failed.value = false
  try {
    const found = await props.search(text)
    if (id === request) results.value = found // ignore stale responses
  } catch {
    if (id === request) {
      results.value = []
      failed.value = true
    }
  } finally {
    if (id === request) {
      loading.value = false
      searched.value = true
    }
  }
}

function choose(location: LocationResult): void {
  emit('select', location)
  query.value = ''
  results.value = []
  searched.value = false
}
const detail = (l: LocationResult) =>
  [l.admin1, l.country, `${formatNumber(l.latitude, 2, props.locale)}, ${formatNumber(l.longitude, 2, props.locale)}`]
    .filter(Boolean)
    .join(' · ')
</script>

<template>
  <div class="locsearch">
    <v-text-field
      v-model="query"
      :placeholder="t.placeholder"
      prepend-inner-icon="mdi-magnify"
      :loading="loading"
      density="compact"
      variant="outlined"
      hide-details
      clearable
      maxlength="80"
      autocomplete="off"
      data-testid="location-search-input"
    />
    <v-list v-if="results.length" density="compact" class="locsearch__list" data-testid="location-results">
      <v-list-item v-for="l in results" :key="l.id ?? `${l.latitude},${l.longitude}`" :title="l.name" :subtitle="detail(l)" @click="choose(l)" />
    </v-list>
    <p v-else-if="searched && !loading" class="locsearch__hint">{{ failed ? t.error : t.empty }}</p>
  </div>
</template>

<style scoped>
.locsearch {
  min-width: 240px;
}
.locsearch__list {
  max-height: 280px;
  overflow-y: auto;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
  border-top: 0;
}
.locsearch__hint {
  margin: 4px 0 0;
  font-size: 0.8125rem;
  opacity: 0.65;
}
</style>
