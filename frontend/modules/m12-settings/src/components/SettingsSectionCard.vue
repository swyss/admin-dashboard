<script setup lang="ts">
import type { SettingsSection } from '@app/api'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import type { SettingValue } from '../store'
import SettingFieldInput from './SettingFieldInput.vue'

const props = defineProps<{ section: SettingsSection; secretsWritable: boolean; saving: boolean }>()
const emit = defineEmits<{ save: [values: Record<string, SettingValue | null>, done: (ok: boolean) => void] }>()

const { t } = useI18n()
const draft = ref<Record<string, SettingValue | null>>({})
const form = ref<{ validate: () => Promise<{ valid: boolean }> } | null>(null)
const count = computed(() => Object.keys(draft.value).length)

function change(key: string, value: SettingValue | null | undefined): void {
  const next = { ...draft.value }
  if (value === undefined) delete next[key]
  else next[key] = value
  draft.value = next
}

async function save(): Promise<void> {
  if (count.value === 0) return
  const result = await form.value?.validate()
  if (result && !result.valid) return
  emit('save', { ...draft.value }, (ok) => {
    if (ok) draft.value = {}
  })
}
</script>

<template>
  <v-card border flat :data-testid="`section-${section.id}`">
    <v-card-title class="d-flex flex-wrap align-center ga-2">
      {{ t(`settings.sections.${section.id}`) }}
      <v-spacer />
      <span class="text-body-small text-medium-emphasis">{{ t('settings.changes', count) }}</span>
    </v-card-title>
    <v-card-subtitle class="text-wrap">{{ t(`settings.sectionHints.${section.id}`) }}</v-card-subtitle>
    <v-form ref="form" @submit.prevent="save">
      <v-card-text class="sgrid">
        <SettingFieldInput
          v-for="field in section.fields"
          :key="field.key"
          :field="field"
          :draft="draft[field.key]"
          :secrets-writable="secretsWritable"
          :class="{ 'sgrid__wide': field.kind === 'list' || field.kind === 'multiselect' }"
          @change="(v) => change(field.key, v)"
        />
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" :disabled="count === 0" @click="draft = {}">{{ t('settings.discard') }}</v-btn>
        <v-btn type="submit" color="primary" variant="flat" :disabled="count === 0" :loading="props.saving" :data-testid="`save-${section.id}`">
          {{ t('settings.save') }}
        </v-btn>
      </v-card-actions>
    </v-form>
  </v-card>
</template>

<style scoped>
.sgrid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 4px 12px;
}
.sgrid__wide {
  grid-column: 1 / -1;
}
</style>
