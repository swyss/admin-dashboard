<script setup lang="ts">
import { computed, ref } from 'vue'
import type { BoardNote, NoteColorName } from '../types'
import { formatTime } from '../utils/format'

const props = withDefaults(
  defineProps<{
    notes: readonly BoardNote[]
    editable?: boolean
    maxLength?: number
    locale?: string
    labels?: Partial<{ placeholder: string; add: string; pin: string; unpin: string; remove: string; empty: string }>
  }>(),
  { editable: false, maxLength: 1000, locale: undefined, labels: () => ({}) },
)
const emit = defineEmits<{
  add: [note: { text: string; color: NoteColorName }]
  pin: [id: number | string, pinned: boolean]
  remove: [id: number | string]
}>()

const t = computed(() => ({
  placeholder: 'Write a note …',
  add: 'Add',
  pin: 'Pin',
  unpin: 'Unpin',
  remove: 'Remove',
  empty: 'No notes yet',
  ...props.labels,
}))
const COLORS: NoteColorName[] = ['yellow', 'blue', 'green', 'pink', 'grey']
const text = ref('')
const color = ref<NoteColorName>('yellow')
const sorted = computed(() => props.notes.slice().sort((a, b) => Number(b.pinned) - Number(a.pinned) || b.createdAt.localeCompare(a.createdAt)))

function add(): void {
  const value = text.value.trim()
  if (!value) return
  emit('add', { text: value.slice(0, props.maxLength), color: color.value })
  text.value = ''
}
</script>

<template>
  <section class="board">
    <form v-if="editable" class="board__form" @submit.prevent="add">
      <textarea v-model="text" :placeholder="t.placeholder" :maxlength="maxLength" rows="2" class="board__input" data-testid="note-input" />
      <div class="board__tools">
        <button
          v-for="c in COLORS"
          :key="c"
          type="button"
          class="board__swatch"
          :class="[`board__note--${c}`, { 'board__swatch--active': c === color }]"
          :aria-label="c"
          :aria-pressed="c === color"
          @click="color = c"
        />
        <v-btn type="submit" size="small" variant="tonal" :disabled="!text.trim()" data-testid="note-add">{{ t.add }}</v-btn>
      </div>
    </form>
    <p v-if="!sorted.length" class="board__empty">{{ t.empty }}</p>
    <div class="board__grid">
      <article v-for="n in sorted" :key="n.id" class="board__note" :class="`board__note--${n.color}`">
        <p class="board__text">{{ n.text }}</p>
        <footer class="board__foot">
          <span>{{ n.author }} · {{ formatTime(n.createdAt, 'day', locale) }}</span>
          <template v-if="editable">
            <button
              type="button"
              class="board__icon mdi"
              :class="n.pinned ? 'mdi-pin' : 'mdi-pin-outline'"
              :aria-label="n.pinned ? t.unpin : t.pin"
              @click="emit('pin', n.id, !n.pinned)"
            />
            <button type="button" class="board__icon mdi mdi-close" :aria-label="t.remove" @click="emit('remove', n.id)" />
          </template>
          <span v-else-if="n.pinned" class="mdi mdi-pin board__icon" aria-hidden="true" />
        </footer>
      </article>
    </div>
  </section>
</template>

<style scoped>
.board {
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.board__form {
  margin-bottom: 12px;
}
.board__input {
  width: 100%;
  padding: 6px 8px;
  font: inherit;
  font-size: 0.875rem;
  color: inherit;
  background: transparent;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), 0.3);
  border-radius: 4px;
  resize: vertical;
}
.board__tools {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 4px;
}
.board__tools .v-btn {
  margin-left: auto;
}
.board__swatch {
  width: 18px;
  height: 18px;
  padding: 0;
  border: 1px solid rgba(0, 0, 0, 0.2);
  border-radius: 50%;
  cursor: pointer;
}
.board__swatch--active {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
  outline-offset: 1px;
}
.board__empty {
  margin: 0;
  opacity: 0.65;
}
.board__grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
  gap: 8px;
}
.board__note {
  display: flex;
  flex-direction: column;
  padding: 8px 10px;
  color: #222;
  border-radius: 4px;
}
.board__note--yellow {
  background: #fff3b0;
}
.board__note--blue {
  background: #d6e8ff;
}
.board__note--green {
  background: #d8f3dc;
}
.board__note--pink {
  background: #ffd9e4;
}
.board__note--grey {
  background: #e6e6e6;
}
.board__text {
  flex: 1;
  margin: 0;
  font-size: 0.875rem;
  white-space: pre-line;
  overflow-wrap: anywhere;
}
.board__foot {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-top: 6px;
  font-size: 0.6875rem;
  opacity: 0.7;
}
.board__foot > span:first-child {
  flex: 1;
}
.board__icon {
  padding: 0 2px;
  font-size: 15px;
  color: inherit;
  background: none;
  border: 0;
  cursor: pointer;
}
</style>
