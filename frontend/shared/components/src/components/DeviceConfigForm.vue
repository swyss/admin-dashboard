<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { ConfigFieldSpec } from '../types'

type Value = string | number | boolean

const props = withDefaults(
  defineProps<{
    fields: readonly ConfigFieldSpec[]
    modelValue: Record<string, Value>
    readonly?: boolean
    saving?: boolean
    /** Display names per field key */
    fieldLabels?: Record<string, string>
    labels?: Partial<{ save: string; reset: string; invalid: string; range: string }>
  }>(),
  { readonly: false, saving: false, fieldLabels: () => ({}), labels: () => ({}) },
)
const emit = defineEmits<{ save: [changes: Record<string, Value>] }>()

const t = computed(() => ({ save: 'Save', reset: 'Reset', invalid: 'Invalid value', range: '{min} – {max}', ...props.labels }))
const draft = ref<Record<string, Value>>({})
watch(
  () => props.modelValue,
  (value) => (draft.value = { ...value }),
  { immediate: true, deep: true },
)

function error(f: ConfigFieldSpec): string | null {
  const v = draft.value[f.key]
  if (f.type === 'int' || f.type === 'float') {
    if (typeof v !== 'number' || !Number.isFinite(v)) return t.value.invalid
    if (f.type === 'int' && !Number.isInteger(v)) return t.value.invalid
    if ((f.min !== null && f.min !== undefined && v < f.min) || (f.max !== null && f.max !== undefined && v > f.max)) {
      return t.value.range.replace('{min}', String(f.min)).replace('{max}', String(f.max))
    }
  }
  if (f.type === 'string' && typeof v === 'string' && f.maxLength && v.length > f.maxLength) return t.value.invalid
  if (f.type === 'select' && !(f.options ?? []).includes(String(v))) return t.value.invalid
  return null
}
const changes = computed(() =>
  Object.fromEntries(props.fields.filter((f) => draft.value[f.key] !== props.modelValue[f.key]).map((f) => [f.key, draft.value[f.key]!])),
)
const valid = computed(() => props.fields.every((f) => error(f) === null))
const dirty = computed(() => Object.keys(changes.value).length > 0)

function setNumber(key: string, raw: string): void {
  draft.value = { ...draft.value, [key]: raw === '' ? Number.NaN : Number(raw) }
}
const label = (f: ConfigFieldSpec) => props.fieldLabels[f.key] ?? f.key
</script>

<template>
  <form class="dcfg" @submit.prevent="valid && dirty && emit('save', changes)">
    <div v-for="f in fields" :key="f.key" class="dcfg__row">
      <label :for="`cfg-${f.key}`" class="dcfg__label">{{ label(f) }}<span v-if="f.unit" class="dcfg__unit"> ({{ f.unit }})</span></label>
      <input
        v-if="f.type === 'bool'"
        :id="`cfg-${f.key}`"
        type="checkbox"
        :checked="Boolean(draft[f.key])"
        :disabled="readonly"
        :data-testid="`cfg-${f.key}`"
        @change="draft = { ...draft, [f.key]: ($event.target as HTMLInputElement).checked }"
      />
      <select
        v-else-if="f.type === 'select'"
        :id="`cfg-${f.key}`"
        v-model="draft[f.key]"
        :disabled="readonly"
        class="dcfg__input"
        :data-testid="`cfg-${f.key}`"
      >
        <option v-for="o in f.options ?? []" :key="o" :value="o">{{ fieldLabels[`${f.key}.${o}`] ?? o }}</option>
      </select>
      <input
        v-else-if="f.type === 'string'"
        :id="`cfg-${f.key}`"
        v-model="draft[f.key]"
        type="text"
        :maxlength="f.maxLength ?? undefined"
        :disabled="readonly"
        class="dcfg__input"
        :data-testid="`cfg-${f.key}`"
      />
      <input
        v-else
        :id="`cfg-${f.key}`"
        type="number"
        :value="Number.isFinite(draft[f.key] as number) ? draft[f.key] : ''"
        :min="f.min ?? undefined"
        :max="f.max ?? undefined"
        :step="f.step ?? (f.type === 'int' ? 1 : 'any')"
        :disabled="readonly"
        class="dcfg__input"
        :aria-invalid="error(f) !== null"
        :data-testid="`cfg-${f.key}`"
        @input="setNumber(f.key, ($event.target as HTMLInputElement).value)"
      />
      <span v-if="error(f)" class="dcfg__error" role="alert">{{ error(f) }}</span>
    </div>
    <div v-if="!readonly" class="dcfg__actions">
      <v-btn variant="text" size="small" :disabled="!dirty || saving" @click="draft = { ...modelValue }">{{ t.reset }}</v-btn>
      <v-btn type="submit" color="primary" size="small" :loading="saving" :disabled="!dirty || !valid" data-testid="cfg-save">
        {{ t.save }}
      </v-btn>
    </div>
  </form>
</template>

<style scoped>
.dcfg {
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.dcfg__row {
  display: grid;
  grid-template-columns: minmax(140px, 1fr) minmax(120px, 1.2fr);
  align-items: center;
  gap: 2px 12px;
  padding: 4px 0;
  font-size: 0.875rem;
}
.dcfg__unit {
  opacity: 0.55;
}
.dcfg__input {
  width: 100%;
  padding: 4px 8px;
  font: inherit;
  color: inherit;
  background: transparent;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), 0.3);
  border-radius: 4px;
}
.dcfg__input[aria-invalid='true'] {
  border-color: rgb(var(--v-theme-error, 176, 0, 32));
}
.dcfg__input option {
  color: initial;
}
.dcfg__error {
  grid-column: 2;
  font-size: 0.75rem;
  color: rgb(var(--v-theme-error, 176, 0, 32));
}
.dcfg__actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 8px;
}
</style>
