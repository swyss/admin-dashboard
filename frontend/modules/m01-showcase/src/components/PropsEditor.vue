<script setup lang="ts">
import type { PropControl } from '../catalog/types'

defineProps<{ controls: PropControl[] }>()
const values = defineModel<Record<string, unknown>>({ required: true })

function set(key: string, value: unknown): void {
  values.value = { ...values.value, [key]: value }
}

// Number fields deliver strings; keep the prop type numeric (or null when cleared).
function toNumber(value: unknown): number | null {
  if (value === '' || value === null || value === undefined) return null
  const n = Number(value)
  return Number.isFinite(n) ? n : null
}

const optionTitle = (o: string | number | boolean) => (o === false ? 'false' : String(o))
</script>

<template>
  <div class="props-editor">
    <template v-for="c in controls" :key="c.key">
      <v-slider
        v-if="c.type === 'slider'"
        :model-value="values[c.key] as number"
        :label="c.key"
        :min="c.min"
        :max="c.max"
        :step="c.step"
        thumb-label
        hide-details
        density="compact"
        color="primary"
        @update:model-value="set(c.key, $event)"
      />
      <v-text-field
        v-else-if="c.type === 'number'"
        :model-value="values[c.key] as number"
        :label="c.key"
        type="number"
        :min="c.min"
        :max="c.max"
        :step="c.step ?? 1"
        density="compact"
        hide-details
        @update:model-value="set(c.key, toNumber($event))"
      />
      <v-switch
        v-else-if="c.type === 'boolean'"
        :model-value="values[c.key] as boolean"
        :label="c.key"
        color="primary"
        density="compact"
        hide-details
        @update:model-value="set(c.key, $event)"
      />
      <v-select
        v-else-if="c.type === 'select'"
        :model-value="values[c.key]"
        :label="c.key"
        :items="(c.options ?? []).map((o) => ({ title: optionTitle(o), value: o }))"
        density="compact"
        hide-details
        @update:model-value="set(c.key, $event)"
      />
      <label v-else-if="c.type === 'color'" class="props-editor__color">
        <input type="color" :value="values[c.key] as string" @input="set(c.key, ($event.target as HTMLInputElement).value)" />
        <span>{{ c.key }}</span>
        <code>{{ values[c.key] }}</code>
      </label>
      <v-text-field
        v-else
        :model-value="values[c.key] as string"
        :label="c.key"
        density="compact"
        hide-details
        maxlength="200"
        @update:model-value="set(c.key, $event)"
      />
    </template>
  </div>
</template>

<style scoped>
.props-editor {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.props-editor__color {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 0.875rem;
}
.props-editor__color input {
  width: 40px;
  height: 30px;
  border: none;
  background: none;
  cursor: pointer;
}
</style>
