<script setup lang="ts">
import type { SettingField } from '@app/api'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { SettingValue } from '../store'

const props = defineProps<{
  field: SettingField
  /** Draft: undefined = unchanged, null = reset to .env, otherwise the new value */
  draft: SettingValue | null | undefined
  secretsWritable: boolean
}>()
const emit = defineEmits<{ change: [value: SettingValue | null | undefined] }>()

const { t, te } = useI18n()
const label = computed(() => (te(`settings.fields.${props.field.key}.label`) ? t(`settings.fields.${props.field.key}.label`) : props.field.key))
const hint = computed(() => (te(`settings.fields.${props.field.key}.hint`) ? t(`settings.fields.${props.field.key}.hint`) : ''))
const dirty = computed(() => props.draft !== undefined)
const resetting = computed(() => props.draft === null)
const current = computed<SettingValue | null>(() => {
  if (props.draft === undefined) return props.field.value ?? null
  return props.draft === null ? (props.field.envValue ?? null) : props.draft
})
const numeric = computed(() => props.field.kind === 'int' || props.field.kind === 'float')
const range = computed(() => {
  const { min, max } = props.field
  if (min == null && max == null) return ''
  return `${t('settings.range')} ${min ?? '…'} – ${max ?? '…'}`
})
const testId = computed(() => `setting-${props.field.key}`)

function numberRule(v: unknown): true | string {
  const n = Number(v)
  if (v === '' || v === null || !Number.isFinite(n)) return t('settings.required')
  if (props.field.kind === 'int' && !Number.isInteger(n)) return t('settings.outOfRange')
  if ((props.field.min != null && n < props.field.min) || (props.field.max != null && n > props.field.max)) return t('settings.outOfRange')
  return true
}

function setNumber(v: string): void {
  const n = Number(v)
  emit('change', v === '' || !Number.isFinite(n) ? (v as unknown as SettingValue) : n)
}
function setText(v: string | null): void {
  emit('change', v ?? '')
}
function setList(v: unknown): void {
  emit('change', Array.isArray(v) ? v.map((x) => String(x).trim()).filter(Boolean) : [])
}
</script>

<template>
  <div class="sfield" :class="{ 'sfield--dirty': dirty }" :data-testid="testId">
    <div class="sfield__head">
      <span class="sfield__label">{{ label }}</span>
      <code class="sfield__key">{{ field.key }}</code>
      <v-chip size="x-small" variant="tonal" :color="field.source === 'ui' ? 'primary' : undefined" :data-testid="`${testId}-source`">
        {{ t(`settings.source.${field.source}`) }}
      </v-chip>
      <v-chip v-if="!field.live" size="x-small" variant="outlined" color="warning">
        {{ field.restartPending ? t('settings.restartPending') : t('settings.restartOnly') }}
      </v-chip>
      <v-spacer />
      <v-btn
        v-if="dirty"
        size="x-small"
        variant="text"
        icon="mdi-undo"
        :title="t('settings.undo')"
        :aria-label="t('settings.undo')"
        @click="emit('change', undefined)"
      />
      <v-btn
        v-if="field.source === 'ui' && !resetting"
        size="x-small"
        variant="text"
        icon="mdi-backup-restore"
        :title="t('settings.resetField')"
        :aria-label="t('settings.resetField')"
        :data-testid="`${testId}-reset`"
        @click="emit('change', null)"
      />
    </div>

    <v-switch
      v-if="field.kind === 'bool'"
      :model-value="Boolean(current)"
      color="primary"
      density="compact"
      hide-details
      inset
      :disabled="resetting"
      @update:model-value="(v: boolean | null) => emit('change', Boolean(v))"
    />
    <v-text-field
      v-else-if="numeric"
      :model-value="current as number"
      type="number"
      density="compact"
      :step="field.kind === 'int' ? 1 : 'any'"
      :min="field.min ?? undefined"
      :max="field.max ?? undefined"
      :rules="[numberRule]"
      :hint="[hint, range].filter(Boolean).join(' · ')"
      persistent-hint
      :disabled="resetting"
      @update:model-value="setNumber"
    />
    <v-select
      v-else-if="field.kind === 'select'"
      :model-value="current as string"
      :items="field.options ?? []"
      density="compact"
      :hint="hint"
      persistent-hint
      :disabled="resetting"
      @update:model-value="(v: string) => emit('change', v)"
    />
    <v-select
      v-else-if="field.kind === 'multiselect'"
      :model-value="(current as string[]) ?? []"
      :items="field.options ?? []"
      multiple
      chips
      closable-chips
      density="compact"
      :hint="hint"
      persistent-hint
      :disabled="resetting"
      @update:model-value="setList"
    />
    <v-combobox
      v-else-if="field.kind === 'list'"
      :model-value="(current as string[]) ?? []"
      multiple
      chips
      closable-chips
      density="compact"
      :hint="[hint, t('settings.listHint')].filter(Boolean).join(' · ')"
      persistent-hint
      :disabled="resetting"
      @update:model-value="setList"
    />
    <v-text-field
      v-else-if="field.kind === 'secret'"
      :model-value="typeof draft === 'string' ? draft : ''"
      type="password"
      autocomplete="new-password"
      density="compact"
      :placeholder="resetting ? '' : field.isSet ? t('settings.secretSet') : t('settings.secretUnset')"
      :hint="secretsWritable ? hint || t('settings.secretNew') : t('settings.secretsDisabled')"
      persistent-hint
      :disabled="!secretsWritable || resetting"
      prepend-inner-icon="mdi-key-variant"
      @update:model-value="(v: string) => emit('change', v === '' ? undefined : v)"
    />
    <v-text-field
      v-else
      :model-value="(current as string) ?? ''"
      density="compact"
      :hint="hint"
      persistent-hint
      :disabled="resetting"
      @update:model-value="setText"
    />
    <div v-if="resetting" class="sfield__reset">{{ t('settings.envValue') }}</div>
  </div>
</template>

<style scoped>
.sfield {
  padding: 8px 10px 10px;
  border-radius: 6px;
  border: 1px solid transparent;
}
.sfield--dirty {
  border-color: rgba(var(--v-theme-primary), 0.5);
  background: rgba(var(--v-theme-primary), 0.04);
}
.sfield__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  min-height: 28px;
  margin-bottom: 2px;
}
.sfield__label {
  font-size: 0.875rem;
  font-weight: 500;
}
.sfield__key {
  font-size: 0.6875rem;
  opacity: 0.6;
}
.sfield__reset {
  font-size: 0.75rem;
  color: rgb(var(--v-theme-primary));
}
</style>
