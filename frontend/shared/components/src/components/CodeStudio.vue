<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import type { BarcodeType, CodeStudioLabels } from '../types'
import { BARCODE_TYPES, MAX_BARCODE_TEXT } from '../utils/barcode'
import BarcodeView from './BarcodeView.vue'


const props = withDefaults(
  defineProps<{
    initialType?: BarcodeType
    initialText?: string
    labels?: Partial<CodeStudioLabels>
  }>(),
  { initialType: 'qrcode', initialText: '', labels: () => ({}) },
)

const DEFAULT_LABELS: CodeStudioLabels = {
  type: 'Type',
  text: 'Content',
  scale: 'Scale',
  color: 'Color',
  background: 'Background',
  includeText: 'Show text',
  download: 'Download SVG',
  presets: 'Examples',
}
const t = computed(() => ({ ...DEFAULT_LABELS, ...props.labels }))

const type = ref<BarcodeType>(props.initialType)
const info = computed(() => BARCODE_TYPES.find((x) => x.type === type.value)!)
const text = ref(props.initialText || info.value.example)
const scale = ref(3)
const color = ref('#000000')
const background = ref('#ffffff')
const includeText = ref(true)
const lastSvg = ref<string | null>(null)
const error = ref<string | null>(null)

// Switch to a valid example when the current text does not fit the new type.
watch(type, () => {
  if (info.value.pattern && !info.value.pattern.test(text.value)) text.value = info.value.example
})

const typeItems = BARCODE_TYPES.map((x) => ({ title: x.name, value: x.type, subtitle: x.twoDimensional ? '2D' : '1D' }))

let downloadUrl: string | null = null
function download(): void {
  if (!lastSvg.value) return
  if (downloadUrl) URL.revokeObjectURL(downloadUrl)
  downloadUrl = URL.createObjectURL(new Blob([lastSvg.value], { type: 'image/svg+xml' }))
  const a = document.createElement('a')
  a.href = downloadUrl
  a.download = `${type.value}-${Date.now()}.svg`
  a.click()
}
onBeforeUnmount(() => {
  if (downloadUrl) URL.revokeObjectURL(downloadUrl)
})

function onRendered(svg: string): void {
  lastSvg.value = svg
  error.value = null
}
function onError(message: string): void {
  lastSvg.value = null
  error.value = message
}
</script>

<template>
  <div class="code-studio">
    <div class="code-studio__controls">
      <v-select v-model="type" :items="typeItems" :label="t.type" density="compact" hide-details="auto">
        <template #item="{ props: itemProps, item }">
          <v-list-item v-bind="itemProps" :subtitle="item.subtitle" />
        </template>
      </v-select>
      <v-textarea
        v-model="text"
        :label="t.text"
        :counter="MAX_BARCODE_TEXT"
        :maxlength="MAX_BARCODE_TEXT"
        :error-messages="error ?? undefined"
        rows="2"
        auto-grow
        density="compact"
      />
      <v-slider v-model="scale" :label="t.scale" :min="1" :max="8" :step="1" thumb-label hide-details density="compact" />
      <div class="code-studio__colors">
        <label>
          <span>{{ t.color }}</span>
          <input v-model="color" type="color" />
        </label>
        <label>
          <span>{{ t.background }}</span>
          <input v-model="background" type="color" />
        </label>
        <v-switch
          v-if="!info.twoDimensional"
          v-model="includeText"
          :label="t.includeText"
          color="primary"
          density="compact"
          hide-details
        />
      </div>
      <div class="code-studio__presets">
        <span class="text-body-small">{{ t.presets }}:</span>
        <v-chip
          v-for="x in BARCODE_TYPES"
          :key="x.type"
          size="small"
          :variant="type === x.type ? 'flat' : 'tonal'"
          color="primary"
          @click="
            type = x.type;
            text = x.example
          "
        >
          {{ x.name }}
        </v-chip>
      </div>
    </div>

    <div class="code-studio__preview">
      <BarcodeView
        :type="type"
        :text="text"
        :scale="scale"
        :color="color"
        :background="background"
        :include-text="includeText"
        @rendered="onRendered"
        @error="onError"
      />
      <v-btn prepend-icon="mdi-download" variant="tonal" :disabled="!lastSvg" @click="download">{{ t.download }}</v-btn>
    </div>
  </div>
</template>

<style scoped>
.code-studio {
  display: grid;
  grid-template-columns: minmax(240px, 1fr) minmax(220px, 1fr);
  gap: 24px;
}
@media (max-width: 700px) {
  .code-studio {
    grid-template-columns: 1fr;
  }
}
.code-studio__controls {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.code-studio__colors {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 16px;
}
.code-studio__colors label {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 0.85rem;
}
.code-studio__colors input[type='color'] {
  width: 36px;
  height: 28px;
  border: none;
  background: none;
  cursor: pointer;
}
.code-studio__presets {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
}
.code-studio__preview {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  padding: 16px;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
  border-radius: 4px;
}
</style>
