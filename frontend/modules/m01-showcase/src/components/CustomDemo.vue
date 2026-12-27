<script setup lang="ts">
import { computed, onBeforeUnmount, ref, shallowRef, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import type { CatalogEntry } from '../catalog/types'
import { buildSnippet } from '../utils/snippet'
import CodeSnippet from './CodeSnippet.vue'
import PropsEditor from './PropsEditor.vue'

const props = defineProps<{ entry: CatalogEntry }>()
const { t } = useI18n()

const descriptor = computed(() => props.entry.custom!)
const values = ref<Record<string, unknown>>({})
const model = shallowRef<unknown>(undefined)

function reset(): void {
  values.value = structuredClone({ ...descriptor.value.defaults })
  model.value = structuredClone(descriptor.value.model)
}
watch(() => props.entry.name, reset, { immediate: true })

const bindings = computed(() => {
  const d = descriptor.value
  const base: Record<string, unknown> = d.compose
    ? d.compose(values.value, d.fixed ?? {})
    : { ...d.fixed, ...values.value }
  if (descriptor.value.model !== undefined) {
    base.modelValue = model.value
    base['onUpdate:modelValue'] = (v: unknown) => (model.value = v)
  }
  return base
})

const snippet = computed(() =>
  buildSnippet(
    props.entry.name,
    Object.fromEntries(Object.entries(values.value).filter(([k]) => !descriptor.value.nested?.includes(k))),
    Object.keys(descriptor.value.fixed ?? {}),
    descriptor.value.model !== undefined,
  ),
)

// -----------------------------------------------------------------------------
// Optional random-walk simulation of one numeric prop
// -----------------------------------------------------------------------------
const simulating = ref(false)
let timer: ReturnType<typeof setInterval> | undefined
watch(simulating, (on) => {
  clearInterval(timer)
  const sim = descriptor.value.simulate
  if (!on || !sim) return
  timer = setInterval(() => {
    const current = Number(values.value[sim.key] ?? sim.min)
    const next = Math.min(sim.max, Math.max(sim.min, current + (Math.random() - 0.5) * 2 * sim.step))
    values.value = { ...values.value, [sim.key]: Math.round(next * 100) / 100 }
  }, 800)
})
watch(() => props.entry.name, () => (simulating.value = false))
onBeforeUnmount(() => clearInterval(timer))
</script>

<template>
  <v-row>
    <v-col cols="12" lg="8">
      <v-card border flat class="mb-4">
        <v-card-text class="demo-stage d-flex align-center justify-center pa-6" data-testid="custom-demo-stage">
          <component :is="descriptor.component" v-bind="bindings" />
        </v-card-text>
        <v-card-actions v-if="descriptor.model !== undefined || descriptor.simulate">
          <v-chip v-if="descriptor.model !== undefined" size="small" variant="tonal" class="ms-2">
            {{ t('showcase.modelValue') }}: {{ JSON.stringify(model) }}
          </v-chip>
          <v-spacer />
          <v-switch
            v-if="descriptor.simulate"
            v-model="simulating"
            :label="t('showcase.simulate')"
            color="primary"
            density="compact"
            hide-details
            class="me-2"
          />
        </v-card-actions>
      </v-card>
      <CodeSnippet :code="snippet" />
    </v-col>
    <v-col cols="12" lg="4">
      <v-card border flat>
        <v-card-item>
          <v-card-title>{{ t('showcase.props') }}</v-card-title>
          <template #append>
            <v-btn size="small" variant="text" prepend-icon="mdi-restore" @click="reset">{{ t('showcase.reset') }}</v-btn>
          </template>
        </v-card-item>
        <v-card-text>
          <PropsEditor v-model="values" :controls="descriptor.controls" />
        </v-card-text>
      </v-card>
    </v-col>
  </v-row>
</template>

<style scoped>
.demo-stage {
  min-height: 280px;
  overflow-x: auto;
}
.demo-stage > :deep(*) {
  max-width: 100%;
}
</style>
