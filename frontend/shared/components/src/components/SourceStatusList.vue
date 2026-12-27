<script setup lang="ts">
import { computed } from 'vue'
import type { DataSourceStatus } from '../types'
import { formatTime } from '../utils/format'

const props = withDefaults(
  defineProps<{
    sources: readonly DataSourceStatus[]
    locale?: string
    labels?: Partial<{ ok: string; stale: string; error: string; updated: string }>
  }>(),
  { locale: undefined, labels: () => ({}) },
)

const t = computed(() => ({ ok: 'OK', stale: 'Cached', error: 'Unavailable', updated: 'Updated', ...props.labels }))
const state = (s: DataSourceStatus) => (!s.ok ? 'error' : s.stale ? 'stale' : 'ok')
const safeUrl = (url: string) => (url.startsWith('https://') ? url : undefined)
</script>

<template>
  <ul class="sources" role="list">
    <li v-for="s in sources" :key="s.id" class="sources__row" :data-testid="`source-${s.id}`">
      <span class="sources__led" :class="`sources__led--${state(s)}`" aria-hidden="true" />
      <div class="sources__body">
        <div class="sources__name">
          <a v-if="safeUrl(s.url)" :href="safeUrl(s.url)" target="_blank" rel="noopener noreferrer">{{ s.name }}</a>
          <span v-else>{{ s.name }}</span>
          <span class="sources__state">{{ t[state(s)] }}<template v-if="s.error"> · {{ s.error }}</template></span>
        </div>
        <div class="sources__attr">
          {{ s.attribution }}
          <template v-if="s.fetchedAt"> · {{ t.updated }} {{ formatTime(s.fetchedAt, 'time', locale) }}</template>
        </div>
      </div>
    </li>
  </ul>
</template>

<style scoped>
.sources {
  margin: 0;
  padding: 0;
  list-style: none;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.sources__row {
  display: flex;
  gap: 10px;
  padding: 6px 0;
  border-bottom: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
.sources__row:last-child {
  border-bottom: 0;
}
.sources__led {
  flex: 0 0 8px;
  height: 8px;
  margin-top: 6px;
  border-radius: 50%;
}
.sources__led--ok {
  background: rgb(var(--v-theme-success, 76, 175, 80));
}
.sources__led--stale {
  background: rgb(var(--v-theme-warning, 251, 140, 0));
}
.sources__led--error {
  background: rgb(var(--v-theme-error, 176, 0, 32));
}
.sources__name {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  font-size: 0.875rem;
}
.sources__name a {
  color: rgb(var(--v-theme-primary, 25, 118, 210));
}
.sources__state {
  font-size: 0.75rem;
  opacity: 0.7;
}
.sources__attr {
  font-size: 0.75rem;
  opacity: 0.6;
}
</style>
