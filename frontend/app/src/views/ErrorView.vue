<script setup lang="ts">
import { useI18n } from 'vue-i18n'

defineProps<{ kind: 'notFound' | 'forbidden' }>()
const { t } = useI18n()
</script>

<template>
  <v-empty-state
    :icon="kind === 'forbidden' ? 'mdi-lock-alert' : 'mdi-map-marker-question'"
    :headline="kind === 'forbidden' ? '403' : '404'"
    :title="t(`errors.${kind}`)"
  >
    <template #actions>
      <v-btn to="/" color="primary" variant="tonal">{{ t('errors.back') }}</v-btn>
    </template>
  </v-empty-state>
</template>
