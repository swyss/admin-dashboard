<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { TodoQuickAddValue } from '../types'
import { isValidDay } from '../utils/planner'

/** One-line form for a todo with due date and target list. */
const props = withDefaults(
  defineProps<{
    lists: { value: string; title: string }[]
    /** Preset due date (YYYY-MM-DD), e.g. the selected calendar day */
    due?: string
    busy?: boolean
    disabled?: boolean
    maxLength?: number
    labels?: Partial<{ placeholder: string; due: string; list: string; add: string }>
  }>(),
  { due: '', busy: false, disabled: false, maxLength: 300, labels: () => ({}) },
)
const emit = defineEmits<{ add: [value: TodoQuickAddValue] }>()

const t = computed(() => ({ placeholder: 'New task…', due: 'Due', list: 'List', add: 'Add', ...props.labels }))
const text = ref('')
const dueDate = ref(props.due)
const list = ref(props.lists[0]?.value ?? '')
watch(
  () => props.due,
  (d) => (dueDate.value = d),
)
watch(
  () => props.lists,
  (items) => {
    if (!items.some((i) => i.value === list.value)) list.value = items[0]?.value ?? ''
  },
)

const valid = computed(() => text.value.trim().length > 0 && isValidDay(dueDate.value) && !!list.value)

function submit(): void {
  if (!valid.value || props.busy || props.disabled) return
  emit('add', { text: text.value.trim().slice(0, props.maxLength), due: dueDate.value, list: list.value })
  text.value = ''
}
</script>

<template>
  <form class="tqa" @submit.prevent="submit">
    <v-text-field
      v-model="text"
      :placeholder="t.placeholder"
      :aria-label="t.placeholder"
      :maxlength="maxLength"
      :disabled="disabled"
      density="compact"
      hide-details
      prepend-inner-icon="mdi-checkbox-marked-circle-plus-outline"
      class="tqa__text"
      data-testid="todo-quick-text"
    />
    <div class="tqa__row">
      <v-text-field v-model="dueDate" type="date" :label="t.due" :disabled="disabled" density="compact" hide-details data-testid="todo-quick-due" />
      <v-select
        v-if="lists.length > 1"
        v-model="list"
        :items="lists"
        :label="t.list"
        :disabled="disabled"
        density="compact"
        hide-details
        data-testid="todo-quick-list"
      />
      <v-btn type="submit" color="primary" variant="tonal" :disabled="!valid || disabled" :loading="busy" data-testid="todo-quick-add">{{ t.add }}</v-btn>
    </div>
  </form>
</template>

<style scoped>
.tqa {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.tqa__row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}
.tqa__row > :deep(.v-input) {
  flex: 1 1 140px;
  min-width: 0;
}
.tqa__row > :deep(.v-btn) {
  flex: 1 0 auto;
}
</style>
