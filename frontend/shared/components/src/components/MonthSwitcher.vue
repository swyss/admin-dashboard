<script setup lang="ts">
import { computed } from 'vue'
import { monthKey, shiftMonth } from '../utils/text'

const props = withDefaults(
  defineProps<{
    /** YYYY-MM */
    modelValue: string
    /** Latest selectable month (default: current month) */
    max?: string | null
    locale?: string
    labels?: Partial<{ previous: string; next: string; current: string }>
  }>(),
  { max: null, locale: undefined, labels: () => ({}) },
)
const emit = defineEmits<{ 'update:modelValue': [month: string] }>()

const t = computed(() => ({ previous: 'Previous month', next: 'Next month', current: 'Current month', ...props.labels }))
const limit = computed(() => props.max ?? monthKey(new Date()))
const label = computed(() => {
  const [y, m] = props.modelValue.split('-').map(Number)
  return new Intl.DateTimeFormat(props.locale, { month: 'long', year: 'numeric' }).format(new Date(y!, m! - 1, 1))
})
</script>

<template>
  <div class="month" role="group" :aria-label="label">
    <button type="button" class="month__btn mdi mdi-chevron-left" :aria-label="t.previous" data-testid="month-prev" @click="emit('update:modelValue', shiftMonth(modelValue, -1))" />
    <span class="month__label" data-testid="month-label">{{ label }}</span>
    <button
      type="button"
      class="month__btn mdi mdi-chevron-right"
      :aria-label="t.next"
      :disabled="modelValue >= limit"
      data-testid="month-next"
      @click="emit('update:modelValue', shiftMonth(modelValue, 1))"
    />
    <button v-if="modelValue !== limit" type="button" class="month__today mdi mdi-calendar-today" :aria-label="t.current" :title="t.current" @click="emit('update:modelValue', limit)" />
  </div>
</template>

<style scoped>
.month {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.month__label {
  min-width: 140px;
  font-weight: 500;
  text-align: center;
  text-transform: capitalize;
}
.month__btn,
.month__today {
  width: 30px;
  height: 30px;
  font-size: 20px;
  color: inherit;
  background: none;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), 0.25);
  border-radius: 4px;
  cursor: pointer;
}
.month__today {
  font-size: 16px;
}
.month__btn:disabled {
  opacity: 0.35;
  cursor: default;
}
</style>
