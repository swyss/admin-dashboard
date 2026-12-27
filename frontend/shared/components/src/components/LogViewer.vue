<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import type { LogEntry, LogLevel } from '../types'

const props = withDefaults(
  defineProps<{
    entries: LogEntry[]
    height?: number
    /** Keep the newest line in view while new lines arrive */
    follow?: boolean
    /** Levels shown initially */
    levels?: LogLevel[]
    locale?: string
    labels?: Partial<{ search: string; empty: string; follow: string }>
  }>(),
  {
    height: 280,
    follow: true,
    levels: () => ['debug', 'info', 'warning', 'error'],
    locale: undefined,
    labels: () => ({}),
  },
)

const t = computed(() => ({ search: 'Filter', empty: 'No entries', follow: 'Follow', ...props.labels }))
const LEVELS: LogLevel[] = ['debug', 'info', 'warning', 'error']
const active = ref<Set<LogLevel>>(new Set(props.levels))
const query = ref('')
const following = ref(props.follow)
const viewport = ref<HTMLElement | null>(null)

function toggle(level: LogLevel): void {
  const next = new Set(active.value)
  if (next.has(level)) next.delete(level)
  else next.add(level)
  active.value = next
}

const visible = computed(() => {
  const q = query.value.trim().toLowerCase()
  return props.entries.filter(
    (e) => active.value.has(e.level) && (!q || `${e.source ?? ''} ${e.message}`.toLowerCase().includes(q)),
  )
})

const timeFmt = computed(
  () => new Intl.DateTimeFormat(props.locale, { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false }),
)
function formatTime(time: LogEntry['time']): string {
  if (time === undefined) return ''
  const ms = typeof time === 'number' ? time : Date.parse(time)
  return Number.isFinite(ms) ? timeFmt.value.format(ms) : ''
}

watch(
  () => visible.value.length,
  async () => {
    if (!following.value) return
    await nextTick()
    if (viewport.value) viewport.value.scrollTop = viewport.value.scrollHeight
  },
  { immediate: true },
)
</script>

<template>
  <div class="logs">
    <div class="logs__toolbar">
      <button
        v-for="l in LEVELS"
        :key="l"
        type="button"
        class="logs__level"
        :class="[`logs__level--${l}`, { 'logs__level--on': active.has(l) }]"
        :aria-pressed="active.has(l)"
        @click="toggle(l)"
      >
        {{ l }}
      </button>
      <input v-model="query" class="logs__search" type="search" :placeholder="t.search" :aria-label="t.search" />
      <label class="logs__follow"><input v-model="following" type="checkbox" /> {{ t.follow }}</label>
    </div>
    <div ref="viewport" class="logs__viewport" :style="{ height: `${height}px` }" role="log" aria-live="off">
      <div v-for="(e, i) in visible" :key="i" class="logs__line" :class="`logs__line--${e.level}`">
        <span class="logs__time">{{ formatTime(e.time) }}</span>
        <span class="logs__tag">{{ e.level.toUpperCase() }}</span>
        <span v-if="e.source" class="logs__source">{{ e.source }}</span>
        <span class="logs__message">{{ e.message }}</span>
      </div>
      <div v-if="visible.length === 0" class="logs__empty">{{ t.empty }}</div>
    </div>
  </div>
</template>

<style scoped>
.logs {
  display: flex;
  flex-direction: column;
  gap: 6px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.logs__toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px;
  font-size: 0.75rem;
}
.logs__level {
  padding: 2px 8px;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
  border-radius: 4px;
  background: transparent;
  color: inherit;
  font: inherit;
  text-transform: uppercase;
  opacity: 0.45;
  cursor: pointer;
}
.logs__level--on {
  opacity: 1;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.06);
}
.logs__search {
  flex: 1;
  min-width: 120px;
  height: 26px;
  padding: 0 8px;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
  border-radius: 4px;
  background: transparent;
  color: inherit;
  font: inherit;
}
.logs__follow {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
.logs__viewport {
  overflow: auto;
  padding: 4px 0;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
  border-radius: 4px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.75rem;
  line-height: 1.6;
}
.logs__line {
  display: flex;
  gap: 8px;
  padding: 0 8px;
  white-space: pre-wrap;
  word-break: break-word;
}
.logs__time {
  flex-shrink: 0;
  opacity: 0.5;
}
.logs__tag {
  flex-shrink: 0;
  width: 56px;
  font-weight: 600;
}
.logs__line--debug .logs__tag {
  opacity: 0.5;
}
.logs__line--info .logs__tag {
  color: rgb(var(--v-theme-info, 33, 150, 243));
}
.logs__line--warning .logs__tag {
  color: rgb(var(--v-theme-warning, 251, 140, 0));
}
.logs__line--error {
  background: rgba(var(--v-theme-error, 176, 0, 32), 0.06);
}
.logs__line--error .logs__tag {
  color: rgb(var(--v-theme-error, 176, 0, 32));
}
.logs__source {
  flex-shrink: 0;
  opacity: 0.6;
}
.logs__empty {
  padding: 8px;
  opacity: 0.6;
}
</style>
