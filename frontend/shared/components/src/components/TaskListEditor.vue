<script setup lang="ts">
import { computed, ref } from 'vue'
import type { TaskDraft, TaskEntry, TaskPriority } from '../types'
import { formatTime, parseDay } from '../utils/format'
import { parseTaskInput } from '../utils/text'

const props = withDefaults(
  defineProps<{
    items: readonly TaskEntry[]
    editable?: boolean
    /** Reference day for overdue (YYYY-MM-DD), default today */
    today?: string | null
    locale?: string
    labels?: Partial<{
      placeholder: string
      hint: string
      add: string
      open: string
      all: string
      empty: string
      remove: string
      up: string
      down: string
      overdue: string
      high: string
      medium: string
      low: string
    }>
  }>(),
  { editable: false, today: null, locale: undefined, labels: () => ({}) },
)
const emit = defineEmits<{
  add: [task: TaskDraft]
  toggle: [id: string, done: boolean]
  remove: [id: string]
  reorder: [ids: string[]]
}>()

const t = computed(() => ({
  placeholder: 'New task …',
  hint: '!high · @2026-12-24 · #tag',
  add: 'Add',
  open: 'Open',
  all: 'All',
  empty: 'No tasks',
  remove: 'Remove',
  up: 'Move up',
  down: 'Move down',
  overdue: 'overdue',
  high: 'High',
  medium: 'Medium',
  low: 'Low',
  ...props.labels,
}))
const input = ref('')
const showDone = ref(true)
const draft = computed(() => parseTaskInput(input.value))
const todayDate = computed(() => (props.today ? parseDay(props.today) : new Date(new Date().setHours(0, 0, 0, 0))))
const rows = computed(() => props.items.filter((i) => showDone.value || !i.done))
const overdue = (item: TaskEntry) => !item.done && !!item.due && parseDay(item.due) < todayDate.value
const PRIORITY_ICON: Record<TaskPriority, string> = { high: 'mdi-chevron-double-up', medium: 'mdi-chevron-up', low: 'mdi-chevron-down' }

function add(): void {
  if (!draft.value.text) return
  emit('add', draft.value)
  input.value = ''
}
function move(id: string, delta: number): void {
  const ids = props.items.map((i) => i.id)
  const from = ids.indexOf(id)
  const to = from + delta
  if (from < 0 || to < 0 || to >= ids.length) return
  ids.splice(to, 0, ids.splice(from, 1)[0]!)
  emit('reorder', ids)
}
</script>

<template>
  <section class="tasks">
    <form v-if="editable" class="tasks__form" @submit.prevent="add">
      <input v-model="input" :placeholder="t.placeholder" maxlength="300" class="tasks__input" data-testid="task-input" />
      <v-btn type="submit" size="small" variant="tonal" :disabled="!draft.text" data-testid="task-add">{{ t.add }}</v-btn>
    </form>
    <div v-if="editable" class="tasks__hint">
      <template v-if="input && (draft.priority || draft.due || draft.tags.length)">
        <span v-if="draft.priority">{{ t[draft.priority] }}</span>
        <span v-if="draft.due">{{ formatTime(draft.due, 'day', locale) }}</span>
        <span v-for="tag in draft.tags" :key="tag">#{{ tag }}</span>
      </template>
      <template v-else>{{ t.hint }}</template>
    </div>
    <div class="tasks__filter" role="group">
      <button type="button" :class="{ active: !showDone }" :aria-pressed="!showDone" @click="showDone = false">{{ t.open }}</button>
      <button type="button" :class="{ active: showDone }" :aria-pressed="showDone" @click="showDone = true">{{ t.all }}</button>
    </div>
    <p v-if="!rows.length" class="tasks__empty">{{ t.empty }}</p>
    <ul v-else class="tasks__list" role="list">
      <li v-for="item in rows" :key="item.id" class="tasks__row" :class="{ 'tasks__row--done': item.done }" :data-testid="`task-${item.id}`">
        <input
          type="checkbox"
          :checked="item.done"
          :disabled="!editable"
          :aria-label="item.text"
          :data-testid="`task-toggle-${item.id}`"
          @change="emit('toggle', item.id, !item.done)"
        />
        <span v-if="item.priority" class="mdi tasks__prio" :class="[PRIORITY_ICON[item.priority], `tasks__prio--${item.priority}`]" :title="t[item.priority]" />
        <span class="tasks__text">{{ item.text }}</span>
        <span v-for="tag in item.tags ?? []" :key="tag" class="tasks__tag">#{{ tag }}</span>
        <span v-if="item.due" class="tasks__due" :class="{ 'tasks__due--overdue': overdue(item) }">
          {{ formatTime(item.due, 'day', locale) }}<template v-if="overdue(item)"> · {{ t.overdue }}</template>
        </span>
        <template v-if="editable">
          <button type="button" class="tasks__icon mdi mdi-arrow-up" :aria-label="t.up" @click="move(item.id, -1)" />
          <button type="button" class="tasks__icon mdi mdi-arrow-down" :aria-label="t.down" @click="move(item.id, 1)" />
          <button type="button" class="tasks__icon mdi mdi-close" :aria-label="`${t.remove} ${item.text}`" @click="emit('remove', item.id)" />
        </template>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.tasks {
  min-width: 280px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.tasks__form {
  display: flex;
  gap: 6px;
}
.tasks__input {
  flex: 1;
  min-width: 0;
  padding: 5px 8px;
  font: inherit;
  font-size: 0.875rem;
  color: inherit;
  background: transparent;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), 0.3);
  border-radius: 4px;
}
.tasks__hint {
  display: flex;
  gap: 8px;
  min-height: 18px;
  margin: 2px 0 6px;
  font-size: 0.6875rem;
  opacity: 0.6;
}
.tasks__filter {
  display: inline-flex;
  overflow: hidden;
  margin-bottom: 6px;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), 0.25);
  border-radius: 4px;
}
.tasks__filter button {
  padding: 1px 10px;
  font: inherit;
  font-size: 0.75rem;
  color: inherit;
  background: none;
  border: 0;
  cursor: pointer;
}
.tasks__filter button.active {
  color: rgb(var(--v-theme-on-primary, 255, 255, 255));
  background: rgb(var(--v-theme-primary, 25, 118, 210));
}
.tasks__empty {
  margin: 4px 0 0;
  opacity: 0.6;
}
.tasks__list {
  margin: 0;
  padding: 0;
  list-style: none;
}
.tasks__row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  padding: 5px 0;
  border-bottom: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
  font-size: 0.875rem;
}
.tasks__row--done .tasks__text {
  text-decoration: line-through;
  opacity: 0.55;
}
.tasks__text {
  flex: 1;
  min-width: 120px;
}
.tasks__prio {
  font-size: 16px;
}
.tasks__prio--high {
  color: rgb(var(--v-theme-error, 176, 0, 32));
}
.tasks__prio--medium {
  color: rgb(var(--v-theme-warning, 251, 140, 0));
}
.tasks__prio--low {
  opacity: 0.5;
}
.tasks__tag {
  font-size: 0.75rem;
  color: rgb(var(--v-theme-primary, 25, 118, 210));
}
.tasks__due {
  font-size: 0.75rem;
  opacity: 0.7;
  white-space: nowrap;
}
.tasks__due--overdue {
  color: rgb(var(--v-theme-error, 176, 0, 32));
  opacity: 1;
}
.tasks__icon {
  padding: 0 2px;
  font-size: 15px;
  color: inherit;
  background: none;
  border: 0;
  cursor: pointer;
  opacity: 0.45;
}
.tasks__icon:hover {
  opacity: 0.9;
}
</style>
