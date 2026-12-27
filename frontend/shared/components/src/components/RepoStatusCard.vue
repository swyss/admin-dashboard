<script setup lang="ts">
import { computed } from 'vue'
import type { RepoStateName, RepoStatusData } from '../types'
import { formatTime } from '../utils/format'

const props = withDefaults(
  defineProps<{
    status: RepoStatusData
    busy?: boolean
    /** Shows the sync button */
    canSync?: boolean
    /** Shows "use remote" for conflicts (administrators) */
    canResolve?: boolean
    compact?: boolean
    locale?: string
    labels?: Partial<
      Record<RepoStateName, string> & {
        sync: string
        resolve: string
        lastSync: string
        never: string
        ahead: string
        behind: string
        files: string
        localHint: string
        conflictHint: string
      }
    >
  }>(),
  { busy: false, canSync: false, canResolve: false, compact: false, locale: undefined, labels: () => ({}) },
)
const emit = defineEmits<{ sync: []; resolve: [] }>()

const t = computed(() => ({
  local: 'Local only',
  synced: 'Synchronized',
  ahead: 'Changes not pushed',
  behind: 'Remote is newer',
  conflict: 'Conflict',
  error: 'Sync error',
  unavailable: 'Unavailable',
  sync: 'Sync',
  resolve: 'Use remote',
  lastSync: 'Last sync',
  never: 'never',
  files: 'files',
  localHint: 'No remote configured. Changes are versioned locally.',
  conflictHint: 'Local commits are kept. Resolve in the repository or use the remote state (local commits go to a backup branch).',
  ...props.labels,
}))
const tone = computed(
  () =>
    ({ synced: 'ok', local: 'muted', ahead: 'info', behind: 'info', conflict: 'error', error: 'warning', unavailable: 'error' })[
      props.status.state
    ],
)
</script>

<template>
  <section class="repo" :class="[`repo--${tone}`, { 'repo--compact': compact }]" :data-testid="`repo-${status.key}`">
    <div class="repo__head">
      <span class="repo__led" aria-hidden="true" />
      <strong>{{ status.title }}</strong>
      <span class="repo__state" data-testid="repo-state">{{ t[status.state] }}</span>
      <span v-if="status.ahead" class="repo__count" :title="t.ahead">↑{{ status.ahead }}</span>
      <span v-if="status.behind" class="repo__count" :title="t.behind">↓{{ status.behind }}</span>
      <span class="repo__spacer" />
      <v-btn
        v-if="canSync && status.remote"
        size="small"
        variant="text"
        prepend-icon="mdi-sync"
        :loading="busy"
        :data-testid="`repo-sync-${status.key}`"
        @click="emit('sync')"
      >
        {{ t.sync }}
      </v-btn>
    </div>
    <div v-if="!compact" class="repo__meta">
      <span v-if="status.remote"><span class="mdi mdi-source-branch" aria-hidden="true" /> {{ status.remote }} · {{ status.branch }}</span>
      <span v-else>{{ t.localHint }}</span>
      <span v-if="status.head"><code>{{ status.head }}</code></span>
      <span>{{ status.files }} {{ t.files }}</span>
      <span v-if="status.remote">{{ t.lastSync }}: {{ status.lastSyncAt ? formatTime(status.lastSyncAt, 'datetime', locale) : t.never }}</span>
    </div>
    <p v-if="status.state === 'conflict'" class="repo__hint">{{ t.conflictHint }}</p>
    <p v-if="status.lastError && !compact" class="repo__error">{{ status.lastError }}</p>
    <v-btn v-if="status.state === 'conflict' && canResolve" size="small" color="warning" variant="tonal" class="mt-1" @click="emit('resolve')">
      {{ t.resolve }}
    </v-btn>
  </section>
</template>

<style scoped>
.repo {
  --repo-tone: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.35);
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.repo--ok {
  --repo-tone: rgb(var(--v-theme-success, 76, 175, 80));
}
.repo--info {
  --repo-tone: rgb(var(--v-theme-info, 33, 150, 243));
}
.repo--warning {
  --repo-tone: rgb(var(--v-theme-warning, 251, 140, 0));
}
.repo--error {
  --repo-tone: rgb(var(--v-theme-error, 176, 0, 32));
}
.repo__head {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.875rem;
}
.repo__led {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--repo-tone);
}
.repo__state {
  font-size: 0.75rem;
  color: var(--repo-tone);
}
.repo--muted .repo__state {
  color: inherit;
  opacity: 0.65;
}
.repo__count {
  font-size: 0.75rem;
  font-variant-numeric: tabular-nums;
  opacity: 0.75;
}
.repo__spacer {
  flex: 1;
}
.repo__meta {
  display: flex;
  flex-wrap: wrap;
  gap: 2px 14px;
  margin-top: 2px;
  font-size: 0.75rem;
  opacity: 0.65;
}
.repo__hint,
.repo__error {
  margin: 4px 0 0;
  font-size: 0.75rem;
}
.repo__error {
  color: rgb(var(--v-theme-error, 176, 0, 32));
  overflow-wrap: anywhere;
}
</style>
