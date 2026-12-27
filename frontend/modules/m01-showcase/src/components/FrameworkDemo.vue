<script setup lang="ts">
import { errorMessage } from '@app/core'
import { onErrorCaptured, ref, shallowRef, watch, type Component } from 'vue'
import { useI18n } from 'vue-i18n'
import type { CatalogEntry } from '../catalog/types'
import CodeSnippet from './CodeSnippet.vue'

const props = defineProps<{ entry: CatalogEntry }>()
const { t } = useI18n()

const component = shallowRef<Component | null>(null)
const source = ref('')
const error = ref<string | null>(null)
const tab = ref<'demo' | 'code'>('demo')

watch(
  () => props.entry,
  async (entry) => {
    component.value = null
    error.value = null
    tab.value = 'demo'
    try {
      const [c, s] = await Promise.all([entry.load(), entry.loadSource?.() ?? Promise.resolve('')])
      if (entry !== props.entry) return // navigation happened meanwhile
      component.value = c
      source.value = s
    } catch (e) {
      error.value = errorMessage(e)
    }
  },
  { immediate: true },
)

// A failing demo must not break the whole showcase.
onErrorCaptured((err) => {
  error.value = errorMessage(err)
  return false
})
</script>

<template>
  <v-card border flat>
    <v-tabs v-model="tab" density="compact" color="primary">
      <v-tab value="demo" prepend-icon="mdi-eye">{{ t('showcase.demo') }}</v-tab>
      <v-tab value="code" prepend-icon="mdi-code-tags">{{ t('showcase.code') }}</v-tab>
    </v-tabs>
    <v-divider />
    <v-card-text>
      <v-alert v-if="error" type="error" variant="tonal" :title="t('showcase.loadError')" :text="error" />
      <v-window v-else v-model="tab">
        <v-window-item value="demo">
          <div class="demo-stage pa-2" data-testid="framework-demo-stage">
            <component :is="component" v-if="component" :key="entry.name" />
            <v-skeleton-loader v-else type="article" />
          </div>
        </v-window-item>
        <v-window-item value="code">
          <CodeSnippet :code="source" />
        </v-window-item>
      </v-window>
    </v-card-text>
  </v-card>
</template>

<style scoped>
.demo-stage {
  min-height: 160px;
}
</style>
