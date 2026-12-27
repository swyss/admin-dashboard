<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import MarkdownView from './MarkdownView.vue'

type Mode = 'edit' | 'split' | 'preview'

const props = withDefaults(
  defineProps<{
    modelValue: string
    mode?: Mode
    readonly?: boolean
    rows?: number
    maxLength?: number
    labels?: Partial<{
      edit: string
      split: string
      preview: string
      bold: string
      italic: string
      heading: string
      list: string
      task: string
      link: string
      code: string
      quote: string
      empty: string
      characters: string
    }>
  }>(),
  { mode: 'split', readonly: false, rows: 18, maxLength: 500_000, labels: () => ({}) },
)
const emit = defineEmits<{ 'update:modelValue': [value: string]; 'update:mode': [mode: Mode]; save: [] }>()

const t = computed(() => ({
  edit: 'Edit',
  split: 'Split',
  preview: 'Preview',
  bold: 'Bold',
  italic: 'Italic',
  heading: 'Heading',
  list: 'List',
  task: 'Task',
  link: 'Link',
  code: 'Code',
  quote: 'Quote',
  empty: 'Nothing to preview',
  characters: 'characters',
  ...props.labels,
}))
const area = ref<HTMLTextAreaElement | null>(null)
const localMode = ref<Mode>(props.mode)
const mode = computed({
  get: () => (props.readonly ? 'preview' : localMode.value),
  set: (value: Mode) => {
    localMode.value = value
    emit('update:mode', value)
  },
})

// Wraps the selection (or inserts a line prefix) and keeps the cursor sensible
async function apply(before: string, after = '', linePrefix = false): Promise<void> {
  const el = area.value
  if (!el || props.readonly) return
  const { selectionStart: start, selectionEnd: end, value } = el
  let next: string
  let cursorStart: number
  let cursorEnd: number
  if (linePrefix) {
    const lineStart = value.lastIndexOf('\n', start - 1) + 1
    next = value.slice(0, lineStart) + before + value.slice(lineStart)
    cursorStart = start + before.length
    cursorEnd = end + before.length
  } else {
    const selected = value.slice(start, end)
    next = value.slice(0, start) + before + selected + after + value.slice(end)
    cursorStart = start + before.length
    cursorEnd = cursorStart + selected.length
  }
  if (next.length > props.maxLength) return
  emit('update:modelValue', next)
  await nextTick()
  el.focus()
  el.setSelectionRange(cursorStart, cursorEnd)
}

const TOOLS = [
  { key: 'bold', icon: 'mdi-format-bold', run: () => apply('**', '**') },
  { key: 'italic', icon: 'mdi-format-italic', run: () => apply('_', '_') },
  { key: 'heading', icon: 'mdi-format-header-2', run: () => apply('## ', '', true) },
  { key: 'list', icon: 'mdi-format-list-bulleted', run: () => apply('- ', '', true) },
  { key: 'task', icon: 'mdi-checkbox-marked-outline', run: () => apply('- [ ] ', '', true) },
  { key: 'quote', icon: 'mdi-format-quote-close', run: () => apply('> ', '', true) },
  { key: 'code', icon: 'mdi-code-tags', run: () => apply('`', '`') },
  { key: 'link', icon: 'mdi-link-variant', run: () => apply('[', '](https://)') },
] as const

function onKeydown(event: KeyboardEvent): void {
  const mod = event.ctrlKey || event.metaKey
  if (mod && event.key.toLowerCase() === 's') {
    event.preventDefault()
    emit('save')
  } else if (mod && event.key.toLowerCase() === 'b') {
    event.preventDefault()
    void apply('**', '**')
  } else if (mod && event.key.toLowerCase() === 'i') {
    event.preventDefault()
    void apply('_', '_')
  } else if (event.key === 'Tab' && !event.shiftKey) {
    event.preventDefault()
    void apply('  ')
  }
}
</script>

<template>
  <div class="mded" :class="`mded--${mode}`">
    <div class="mded__bar">
      <template v-if="!readonly">
        <button
          v-for="tool in TOOLS"
          :key="tool.key"
          type="button"
          class="mded__tool mdi"
          :class="tool.icon"
          :title="t[tool.key]"
          :aria-label="t[tool.key]"
          :disabled="mode === 'preview'"
          @click="tool.run()"
        />
      </template>
      <span class="mded__count">{{ modelValue.length.toLocaleString() }} {{ t.characters }}</span>
      <div v-if="!readonly" class="mded__modes" role="group">
        <button
          v-for="m in ['edit', 'split', 'preview'] as const"
          :key="m"
          type="button"
          class="mded__mode"
          :class="{ 'mded__mode--active': mode === m }"
          :aria-pressed="mode === m"
          :data-testid="`editor-mode-${m}`"
          @click="mode = m"
        >
          {{ t[m] }}
        </button>
      </div>
    </div>
    <div class="mded__body">
      <textarea
        v-if="mode !== 'preview'"
        ref="area"
        class="mded__input"
        :value="modelValue"
        :rows="rows"
        :maxlength="maxLength"
        :readonly="readonly"
        spellcheck="true"
        data-testid="markdown-input"
        @input="emit('update:modelValue', ($event.target as HTMLTextAreaElement).value)"
        @keydown="onKeydown"
      />
      <div v-if="mode !== 'edit'" class="mded__preview">
        <MarkdownView :source="modelValue" :empty-label="t.empty" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.mded {
  display: flex;
  flex-direction: column;
  min-width: 280px;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
  border-radius: 4px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.mded__bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 2px;
  padding: 4px 6px;
  border-bottom: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
.mded__tool {
  width: 28px;
  height: 28px;
  font-size: 18px;
  color: inherit;
  background: none;
  border: 0;
  border-radius: 4px;
  cursor: pointer;
}
.mded__tool:hover:not(:disabled) {
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.06);
}
.mded__tool:disabled {
  opacity: 0.35;
  cursor: default;
}
.mded__count {
  margin-left: auto;
  padding: 0 8px;
  font-size: 0.6875rem;
  opacity: 0.55;
  font-variant-numeric: tabular-nums;
}
.mded__modes {
  display: flex;
  overflow: hidden;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), 0.25);
  border-radius: 4px;
}
.mded__mode {
  padding: 2px 10px;
  font: inherit;
  font-size: 0.75rem;
  color: inherit;
  background: none;
  border: 0;
  cursor: pointer;
}
.mded__mode--active {
  color: rgb(var(--v-theme-on-primary, 255, 255, 255));
  background: rgb(var(--v-theme-primary, 25, 118, 210));
}
.mded__body {
  display: grid;
  min-height: 240px;
}
.mded--split .mded__body {
  grid-template-columns: 1fr 1fr;
}
.mded__input {
  width: 100%;
  padding: 10px 12px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.875rem;
  line-height: 1.55;
  color: inherit;
  background: transparent;
  border: 0;
  outline: none;
  resize: vertical;
  tab-size: 2;
}
.mded__preview {
  padding: 10px 14px;
  overflow: auto;
}
.mded--split .mded__preview {
  border-left: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
@media (max-width: 800px) {
  .mded--split .mded__body {
    grid-template-columns: 1fr;
  }
  .mded--split .mded__preview {
    border-top: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
    border-left: 0;
  }
}
</style>
