<script setup lang="ts">
import type { ComponentDefaults } from '@app/api'
import { builtInDefault, configurableProps } from '@app/components'
import { customEntries } from '@app/module-showcase/catalog'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import type { PropValue } from '../store'

const props = defineProps<{ defaults: ComponentDefaults; saving: boolean }>()
const emit = defineEmits<{
  save: [name: string, values: Record<string, PropValue>, done: (ok: boolean) => void]
  resetAll: []
}>()

const { t, te } = useI18n()

/**
 * Instance data (measured values, states, captions) is set by the modules;
 * only presentation and behaviour props are offered as global defaults.
 */
const INSTANCE_PROPS = new Set([
  'value', 'modelValue', 'label', 'title', 'text', 'name', 'tag', 'subtitle', 'message', 'description',
  'state', 'status', 'mode', 'active', 'fault', 'running', 'flowing', 'jam', 'online', 'disabled',
  'pv', 'sp', 'out', 'position', 'setpoint', 'level', 'speed', 'current', 'frequency', 'items', 'total',
  'temperature', 'hotIn', 'hotOut', 'coldIn', 'coldOut', 'agitatorRunning', 'agitatorSpeed',
  'heating', 'cooling', 'filling', 'discharging', 'batchId', 'recipe', 'startNumber', 'kind', 'code',
])

const search = ref('')
const selected = ref<string | null>(null)
const draft = ref<Record<string, PropValue>>({})
const savedHint = ref(false)

interface Configurable {
  key: string
  type: 'number' | 'slider' | 'boolean' | 'select' | 'text' | 'color'
  min?: number
  max?: number
  step?: number
  options?: readonly (string | number | boolean)[]
}

const entries = computed(() =>
  customEntries
    .map((entry) => {
      const custom = entry.custom!
      const available = new Set(configurableProps(custom.component))
      const controls = custom.controls.filter(
        (c) => available.has(c.key) && !INSTANCE_PROPS.has(c.key) && c.key !== custom.simulate?.key,
      ) as Configurable[]
      return { entry, controls }
    })
    .filter(({ entry }) => entry.name.toLowerCase().includes(search.value.trim().toLowerCase()))
    .sort((a, b) => a.entry.name.localeCompare(b.entry.name)),
)
const groups = computed(() => {
  const map = new Map<string, typeof entries.value>()
  for (const item of entries.value) {
    const list = map.get(item.entry.category) ?? []
    list.push(item)
    map.set(item.entry.category, list)
  }
  return [...map.entries()]
})
const current = computed(() => entries.value.find((e) => e.entry.name === selected.value) ?? null)
const saved = computed(() => (selected.value ? (props.defaults[selected.value] ?? {}) : {}))
const dirty = computed(() => JSON.stringify(sortKeys(draft.value)) !== JSON.stringify(sortKeys(saved.value)))

function sortKeys(o: Record<string, unknown>): Record<string, unknown> {
  return Object.fromEntries(Object.entries(o).sort(([a], [b]) => a.localeCompare(b)))
}
function categoryLabel(category: string): string {
  return te(`showcase.categories.${category}`) ? t(`showcase.categories.${category}`) : category
}
function overrideCount(name: string): number {
  return Object.keys(props.defaults[name] ?? {}).length
}

watch(
  [selected, () => props.defaults],
  () => {
    draft.value = { ...saved.value }
  },
  { immediate: true },
)

function setProp(key: string, value: unknown, type: Configurable['type']): void {
  const next = { ...draft.value }
  if (value === null || value === undefined || value === '') delete next[key]
  else if (type === 'number' || type === 'slider') {
    const n = Number(value)
    if (Number.isFinite(n)) next[key] = n
  } else if (typeof value === 'boolean' || typeof value === 'number' || typeof value === 'string') next[key] = value
  draft.value = next
}
function clearProp(key: string): void {
  const next = { ...draft.value }
  delete next[key]
  draft.value = next
}
function builtIn(key: string): string {
  const value = current.value ? builtInDefault(current.value.entry.custom!.component, key) : undefined
  return value === undefined || value === null ? '–' : String(value)
}

/** Preview: showcase sample data with the drafted defaults on top */
const preview = computed(() => {
  const c = current.value?.entry.custom
  if (!c) return null
  const values = { ...c.defaults, ...draft.value }
  const bindings: Record<string, unknown> = c.compose ? c.compose(values, c.fixed ?? {}) : { ...c.fixed, ...values }
  if (c.model !== undefined) bindings.modelValue = structuredClone(c.model)
  return { component: c.component, bindings }
})

function save(): void {
  if (!selected.value) return
  emit('save', selected.value, { ...draft.value }, (ok) => {
    savedHint.value = ok
  })
}
function reload(): void {
  window.location.reload()
}
</script>

<template>
  <div class="cdefaults">
    <v-card border flat class="cdefaults__list">
      <v-card-text class="pb-0">
        <v-text-field v-model="search" :label="t('settings.components.search')" prepend-inner-icon="mdi-magnify" density="compact" hide-details clearable data-testid="components-search" />
      </v-card-text>
      <v-list density="compact" nav class="cdefaults__nav">
        <template v-for="[category, items] in groups" :key="category">
          <v-list-subheader>{{ categoryLabel(category) }}</v-list-subheader>
          <v-list-item
            v-for="item in items"
            :key="item.entry.name"
            :active="selected === item.entry.name"
            color="primary"
            :data-testid="`component-${item.entry.name}`"
            @click="selected = item.entry.name"
          >
            <v-list-item-title>{{ item.entry.name }}</v-list-item-title>
            <template #append>
              <v-badge v-if="overrideCount(item.entry.name)" :content="overrideCount(item.entry.name)" color="primary" inline />
            </template>
          </v-list-item>
        </template>
      </v-list>
      <v-card-actions>
        <v-btn color="error" variant="text" size="small" prepend-icon="mdi-delete-sweep" :disabled="Object.keys(defaults).length === 0" @click="emit('resetAll')">
          {{ t('settings.components.resetAll') }}
        </v-btn>
      </v-card-actions>
    </v-card>

    <v-card border flat class="cdefaults__detail">
      <template v-if="current">
        <v-card-title>{{ current.entry.name }}</v-card-title>
        <v-card-subtitle class="text-wrap">{{ t('settings.components.hint') }}</v-card-subtitle>
        <v-alert v-if="savedHint" type="success" variant="tonal" density="compact" class="mx-4 mt-3" data-testid="components-saved">
          {{ t('settings.components.reloadHint') }}
          <template #append>
            <v-btn size="small" variant="text" @click="reload">{{ t('settings.components.reloadNow') }}</v-btn>
          </template>
        </v-alert>
        <v-card-text>
          <div class="cdefaults__preview">
            <div class="text-body-small text-medium-emphasis mb-2">{{ t('settings.components.preview') }}</div>
            <component :is="preview.component" v-if="preview" v-bind="preview.bindings" />
          </div>
          <p v-if="current.controls.length === 0" class="text-medium-emphasis mt-4">{{ t('settings.components.noProps') }}</p>
          <div class="cdefaults__props">
            <div v-for="c in current.controls" :key="c.key" class="cdefaults__prop" :class="{ 'cdefaults__prop--set': c.key in draft }" :data-testid="`prop-${c.key}`">
              <div class="cdefaults__prop-head">
                <code>{{ c.key }}</code>
                <span class="text-body-small text-medium-emphasis">{{ t('settings.components.builtIn') }}: {{ builtIn(c.key) }}</span>
                <v-spacer />
                <v-btn v-if="c.key in draft" icon="mdi-close" size="x-small" variant="text" :aria-label="t('settings.undo')" @click="clearProp(c.key)" />
              </div>
              <v-switch
                v-if="c.type === 'boolean'"
                :model-value="(draft[c.key] as boolean | undefined) ?? Boolean(builtInDefault(current.entry.custom!.component, c.key))"
                color="primary"
                density="compact"
                hide-details
                inset
                @update:model-value="(v: boolean | null) => setProp(c.key, Boolean(v), c.type)"
              />
              <v-select
                v-else-if="c.type === 'select'"
                :model-value="draft[c.key] ?? null"
                :items="[...(c.options ?? [])]"
                density="compact"
                hide-details
                clearable
                @update:model-value="(v: unknown) => setProp(c.key, v, c.type)"
              />
              <v-text-field
                v-else-if="c.type === 'number' || c.type === 'slider'"
                :model-value="draft[c.key] ?? ''"
                type="number"
                :min="c.min"
                :max="c.max"
                :step="c.step ?? 'any'"
                density="compact"
                hide-details
                @update:model-value="(v: string) => setProp(c.key, v === '' ? null : v, c.type)"
              />
              <v-text-field
                v-else
                :model-value="draft[c.key] ?? ''"
                maxlength="120"
                density="compact"
                hide-details
                @update:model-value="(v: string) => setProp(c.key, v, c.type)"
              />
            </div>
          </div>
        </v-card-text>
        <v-card-actions>
          <v-btn variant="text" color="error" :disabled="Object.keys(saved).length === 0" @click="draft = {}">{{ t('settings.components.resetComponent') }}</v-btn>
          <v-spacer />
          <v-btn color="primary" variant="flat" :disabled="!dirty" :loading="saving" data-testid="components-save" @click="save">
            {{ t('settings.components.save') }}
          </v-btn>
        </v-card-actions>
      </template>
      <v-card-text v-else class="text-medium-emphasis">{{ t('settings.components.none') }}</v-card-text>
    </v-card>
  </div>
</template>

<style scoped>
.cdefaults {
  display: grid;
  grid-template-columns: minmax(240px, 300px) 1fr;
  gap: 16px;
  align-items: start;
}
@media (max-width: 960px) {
  .cdefaults {
    grid-template-columns: 1fr;
  }
}
.cdefaults__nav {
  max-height: 60vh;
  overflow-y: auto;
}
.cdefaults__preview {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  padding: 12px;
  border-radius: 6px;
  background: rgba(var(--v-theme-on-surface), 0.03);
  overflow-x: auto;
}
.cdefaults__props {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 8px 12px;
  margin-top: 12px;
}
.cdefaults__prop {
  padding: 6px 8px;
  border-radius: 6px;
  border: 1px solid transparent;
}
.cdefaults__prop--set {
  border-color: rgba(var(--v-theme-primary), 0.5);
}
.cdefaults__prop-head {
  display: flex;
  align-items: center;
  gap: 6px;
  min-height: 26px;
}
</style>
