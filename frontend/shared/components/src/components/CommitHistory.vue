<script setup lang="ts">
import type { CommitEntry } from '../types'
import { formatTime } from '../utils/format'

withDefaults(
  defineProps<{
    commits: readonly CommitEntry[]
    selected?: string | null
    locale?: string
    emptyLabel?: string
    currentLabel?: string
  }>(),
  { selected: null, locale: undefined, emptyLabel: 'No history', currentLabel: 'current' },
)
const emit = defineEmits<{ select: [sha: string] }>()
</script>

<template>
  <p v-if="!commits.length" class="commits__empty">{{ emptyLabel }}</p>
  <ol v-else class="commits">
    <li v-for="(c, i) in commits" :key="c.sha">
      <button
        type="button"
        class="commits__row"
        :class="{ 'commits__row--selected': c.sha === selected }"
        :aria-pressed="c.sha === selected"
        :data-testid="`commit-${i}`"
        @click="emit('select', c.sha)"
      >
        <span class="commits__dot" aria-hidden="true" />
        <span class="commits__body">
          <span class="commits__msg">{{ c.message }}</span>
          <span class="commits__meta">
            {{ c.author }} · {{ formatTime(c.date, 'datetime', locale) }} · <code>{{ c.sha.slice(0, 7) }}</code>
            <template v-if="i === 0"> · {{ currentLabel }}</template>
          </span>
        </span>
      </button>
    </li>
  </ol>
</template>

<style scoped>
.commits {
  position: relative;
  margin: 0;
  padding: 0;
  list-style: none;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.commits::before {
  position: absolute;
  top: 10px;
  bottom: 10px;
  left: 10px;
  width: 1px;
  content: '';
  background: rgba(var(--v-border-color, 0, 0, 0), 0.2);
}
.commits__empty {
  margin: 0;
  opacity: 0.6;
}
.commits__row {
  position: relative;
  display: flex;
  gap: 10px;
  width: 100%;
  padding: 5px 6px;
  font: inherit;
  color: inherit;
  text-align: left;
  background: none;
  border: 0;
  border-radius: 4px;
  cursor: pointer;
}
.commits__row:hover {
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.05);
}
.commits__row--selected {
  background: rgba(var(--v-theme-primary, 25, 118, 210), 0.12) !important;
}
.commits__dot {
  z-index: 1;
  flex: 0 0 9px;
  height: 9px;
  margin-top: 5px;
  border: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
  border-radius: 50%;
  background: rgb(var(--v-theme-surface, 255, 255, 255));
}
.commits__body {
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.commits__msg {
  font-size: 0.8125rem;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.commits__meta {
  font-size: 0.6875rem;
  opacity: 0.6;
}
.commits__meta code {
  font-size: 0.6875rem;
}
</style>
