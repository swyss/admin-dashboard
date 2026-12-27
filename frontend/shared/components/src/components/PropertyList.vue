<script setup lang="ts">
import { computed, ref } from 'vue'
import type { PropertyItem } from '../types'
import { formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    items: PropertyItem[]
    columns?: 1 | 2
    /** Decimals for numeric values */
    decimals?: number
    locale?: string
    labels?: Partial<{ yes: string; no: string; copy: string; copied: string }>
  }>(),
  { columns: 1, decimals: 2, locale: undefined, labels: () => ({}) },
)

const emit = defineEmits<{ copy: [label: string, value: string] }>()

const t = computed(() => ({ yes: 'yes', no: 'no', copy: 'Copy', copied: 'Copied', ...props.labels }))
const copiedIndex = ref<number | null>(null)

function text(item: PropertyItem): string {
  const v = item.value
  if (v === null || v === undefined || v === '') return '–'
  if (typeof v === 'boolean') return v ? t.value.yes : t.value.no
  const base = typeof v === 'number' ? formatNumber(v, Number.isInteger(v) ? 0 : props.decimals, props.locale) : v
  return item.unit ? `${base} ${item.unit}` : base
}

async function copy(item: PropertyItem, index: number): Promise<void> {
  const value = text(item)
  try {
    await navigator.clipboard?.writeText(value)
  } catch {
    // Clipboard may be unavailable (insecure context); the event still fires
  }
  copiedIndex.value = index
  setTimeout(() => (copiedIndex.value = copiedIndex.value === index ? null : copiedIndex.value), 1500)
  emit('copy', item.label, value)
}
</script>

<template>
  <dl class="props" :class="`props--cols-${columns}`">
    <div v-for="(item, i) in items" :key="item.label" class="props__row">
      <dt>{{ item.label }}</dt>
      <dd :class="{ 'props__mono': item.mono, 'props__empty': text(item) === '–' }">
        <span>{{ text(item) }}</span>
        <button
          v-if="item.copyable && text(item) !== '–'"
          type="button"
          class="props__copy"
          :aria-label="`${t.copy}: ${item.label}`"
          @click="copy(item, i)"
        >
          {{ copiedIndex === i ? t.copied : t.copy }}
        </button>
      </dd>
    </div>
  </dl>
</template>

<style scoped>
.props {
  display: grid;
  gap: 0 32px;
  margin: 0;
  font-size: 0.875rem;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.props--cols-2 {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
.props__row {
  display: grid;
  grid-template-columns: minmax(110px, 40%) 1fr;
  gap: 12px;
  padding: 6px 0;
  border-bottom: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
.props__row dt {
  opacity: 0.6;
}
.props__row dd {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  margin: 0;
  min-width: 0;
  overflow-wrap: anywhere;
  font-variant-numeric: tabular-nums;
}
.props__mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.8125rem;
}
.props__empty {
  opacity: 0.5;
}
.props__copy {
  flex-shrink: 0;
  padding: 0 4px;
  border: none;
  background: none;
  color: rgb(var(--v-theme-primary, 25, 118, 210));
  font: inherit;
  font-size: 0.75rem;
  cursor: pointer;
}
.props__copy:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
}
@media (max-width: 600px) {
  .props--cols-2 {
    grid-template-columns: 1fr;
  }
}
</style>
