<script setup lang="ts">
import { ref, watch } from 'vue'
import type { BarcodeType } from '../types'
import { renderBarcodeSvg, svgToDataUrl } from '../utils/barcode'

const props = withDefaults(
  defineProps<{
    type?: BarcodeType
    text: string
    scale?: number
    color?: string
    background?: string
    includeText?: boolean
    alt?: string
  }>(),
  { type: 'qrcode', scale: 3, color: '#000000', background: '#ffffff', includeText: true, alt: '' },
)

const emit = defineEmits<{ rendered: [svg: string]; error: [message: string] }>()

const src = ref<string | null>(null)
const error = ref<string | null>(null)
let requestId = 0

watch(
  () => [props.type, props.text, props.scale, props.color, props.background, props.includeText],
  async () => {
    const id = ++requestId
    try {
      const svg = await renderBarcodeSvg({
        type: props.type,
        text: props.text,
        scale: props.scale,
        color: props.color,
        background: props.background,
        includeText: props.includeText,
      })
      if (id !== requestId) return // a newer render superseded this one
      src.value = svgToDataUrl(svg)
      error.value = null
      emit('rendered', svg)
    } catch (e) {
      if (id !== requestId) return
      src.value = null
      // bwip-js errors look like "bwipp.ean13badLength: ..."; keep the readable part
      error.value = (e instanceof Error ? e.message : String(e)).replace(/^bwipp?\.\w+:\s*/, '')
      emit('error', error.value)
    }
  },
  { immediate: true },
)
</script>

<template>
  <div class="barcode-view">
    <img v-if="src" :src="src" :alt="alt || `${type}: ${text}`" class="barcode-view__img" />
    <div v-else-if="error" class="barcode-view__error" role="alert">{{ error }}</div>
    <div v-else class="barcode-view__loading" aria-busy="true" />
  </div>
</template>

<style scoped>
.barcode-view {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 80px;
}
.barcode-view__img {
  max-width: 100%;
  image-rendering: pixelated;
}
.barcode-view__error {
  color: rgb(var(--v-theme-error, 176, 0, 32));
  font-size: 0.85rem;
  padding: 12px;
}
.barcode-view__loading {
  width: 80px;
  height: 80px;
  border-radius: 4px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.06);
}
</style>
