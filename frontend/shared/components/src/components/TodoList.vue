<script setup lang="ts">
import { computed, ref } from 'vue'
import type { TodoEntry } from '../types'

const props = withDefaults(
  defineProps<{
    items: TodoEntry[]
    title?: string
    readonly?: boolean
    loading?: boolean
    /** IDs currently being saved (shows progress, blocks double submits) */
    pending?: string[]
    locale?: string
    today?: Date
    maxLength?: number
    labels?: Partial<{
      add: string
      placeholder: string
      due: string
      completed: string
      empty: string
      overdue: string
      today: string
      remove: string
    }>
  }>(),
  {
    title: '',
    readonly: false,
    loading: false,
    pending: () => [],
    locale: undefined,
    today: undefined,
    maxLength: 255,
    labels: () => ({}),
  },
)

const emit = defineEmits<{
  add: [item: { summary: string; due: string | null }]
  toggle: [item: TodoEntry]
  remove: [item: TodoEntry]
}>()

const t = computed(() => ({
  add: 'Add',
  placeholder: 'New item',
  due: 'Due',
  completed: 'Completed',
  empty: 'All done',
  overdue: 'Overdue',
  today: 'Today',
  remove: 'Remove',
  ...props.labels,
}))

const summary = ref('')
const due = ref('')
const showCompleted = ref(false)

const todayKey = computed(() => {
  const d = props.today ?? new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
})

// Open items: overdue first, then by due date, undated last (stable by input order)
const open = computed(() =>
  props.items
    .filter((i) => i.status === 'needs_action')
    .map((item, index) => ({ item, index }))
    .sort((a, b) => (a.item.due ?? '9999').localeCompare(b.item.due ?? '9999') || a.index - b.index)
    .map((x) => x.item),
)
const done = computed(() => props.items.filter((i) => i.status === 'completed'))

const dueFmt = computed(() => new Intl.DateTimeFormat(props.locale, { day: 'numeric', month: 'short', timeZone: 'UTC' }))

function dueInfo(item: TodoEntry): { text: string; color: string } | null {
  if (!item.due) return null
  const key = item.due.slice(0, 10)
  if (key < todayKey.value) return { text: `${t.value.overdue} · ${dueFmt.value.format(new Date(key))}`, color: 'error' }
  if (key === todayKey.value) return { text: t.value.today, color: 'warning' }
  return { text: dueFmt.value.format(new Date(key)), color: 'medium-emphasis' }
}

function submit(): void {
  const value = summary.value.trim()
  if (!value || props.readonly) return
  emit('add', { summary: value.slice(0, props.maxLength), due: due.value || null })
  summary.value = ''
  due.value = ''
}

const isPending = (item: TodoEntry) => props.pending.includes(item.id)
</script>

<template>
  <div class="todo" :aria-busy="loading">
    <div v-if="title" class="todo__header">
      <span class="todo__title">{{ title }}</span>
      <span class="todo__count">{{ open.length }}</span>
    </div>

    <form v-if="!readonly" class="todo__add" @submit.prevent="submit">
      <v-text-field
        v-model="summary"
        :placeholder="t.placeholder"
        :maxlength="maxLength"
        density="compact"
        variant="outlined"
        hide-details
        data-testid="todo-input"
      />
      <input v-model="due" type="date" class="todo__date" :aria-label="t.due" data-testid="todo-due" />
      <v-btn type="submit" icon="mdi-plus" color="primary" variant="text" :aria-label="t.add" :disabled="!summary.trim()" data-testid="todo-add" />
    </form>

    <v-progress-linear v-if="loading" indeterminate color="primary" height="2" />

    <ul class="todo__list" data-testid="todo-open">
      <li v-for="item in open" :key="item.id" class="todo__item" :class="{ 'todo__item--pending': isPending(item) }">
        <v-checkbox-btn
          :model-value="false"
          :disabled="readonly || isPending(item)"
          density="compact"
          color="primary"
          :aria-label="item.summary"
          @update:model-value="emit('toggle', item)"
        />
        <div class="todo__text">
          <span>{{ item.summary }}</span>
          <span v-if="item.description" class="todo__desc">{{ item.description }}</span>
        </div>
        <span v-if="dueInfo(item)" class="todo__due" :class="`text-${dueInfo(item)!.color}`">
          {{ dueInfo(item)!.text }}
        </span>
        <v-btn
          v-if="!readonly"
          icon="mdi-close"
          size="x-small"
          variant="text"
          class="todo__remove"
          :aria-label="`${t.remove}: ${item.summary}`"
          :disabled="isPending(item)"
          @click="emit('remove', item)"
        />
      </li>
      <li v-if="open.length === 0 && !loading" class="todo__empty">
        <v-icon icon="mdi-check-all" size="small" /> {{ t.empty }}
      </li>
    </ul>

    <template v-if="done.length">
      <button type="button" class="todo__toggle-done" :aria-expanded="showCompleted" @click="showCompleted = !showCompleted">
        <v-icon :icon="showCompleted ? 'mdi-chevron-down' : 'mdi-chevron-right'" size="small" />
        {{ t.completed }} ({{ done.length }})
      </button>
      <ul v-if="showCompleted" class="todo__list todo__list--done" data-testid="todo-done">
        <li v-for="item in done" :key="item.id" class="todo__item">
          <v-checkbox-btn
            :model-value="true"
            :disabled="readonly || isPending(item)"
            density="compact"
            :aria-label="item.summary"
            @update:model-value="emit('toggle', item)"
          />
          <div class="todo__text todo__text--done">{{ item.summary }}</div>
          <v-btn
            v-if="!readonly"
            icon="mdi-close"
            size="x-small"
            variant="text"
            class="todo__remove"
            :aria-label="`${t.remove}: ${item.summary}`"
            @click="emit('remove', item)"
          />
        </li>
      </ul>
    </template>
  </div>
</template>

<style scoped>
.todo {
  display: flex;
  flex-direction: column;
  gap: 6px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.todo__header {
  display: flex;
  align-items: center;
  gap: 8px;
}
.todo__title {
  font-weight: 600;
}
.todo__add {
  display: flex;
  gap: 6px;
  align-items: center;
}
.todo__date {
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.38);
  border-radius: 4px;
  height: 40px;
  padding: 0 6px;
  color: inherit;
  background: transparent;
  color-scheme: light dark;
  max-width: 140px;
}
.todo__count {
  font-size: 0.8125rem;
  opacity: 0.6;
}
.todo__due {
  flex-shrink: 0;
  font-size: 0.75rem;
  font-variant-numeric: tabular-nums;
}
.todo__list {
  list-style: none;
  padding: 0;
  margin: 0;
}
.todo__item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 2px 0;
  border-bottom: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.06);
}
.todo__item :deep(.v-selection-control) {
  flex: 0 0 auto;
}
.todo__item--pending {
  opacity: 0.5;
}
.todo__text {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  word-break: break-word;
}
.todo__text--done {
  text-decoration: line-through;
  opacity: 0.55;
}
.todo__desc {
  font-size: 0.75rem;
  opacity: 0.65;
}
.todo__remove {
  opacity: 0;
  transition: opacity 0.15s;
}
.todo__item:hover .todo__remove,
.todo__remove:focus-visible {
  opacity: 1;
}
@media (hover: none) {
  .todo__remove {
    opacity: 0.6;
  }
}
.todo__empty {
  padding: 12px 4px;
  opacity: 0.6;
  font-size: 0.875rem;
}
.todo__toggle-done {
  all: unset;
  cursor: pointer;
  font-size: 0.8rem;
  opacity: 0.75;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-top: 4px;
}
.todo__toggle-done:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
}
</style>
