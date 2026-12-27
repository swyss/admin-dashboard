<script setup lang="ts">
import { ref } from 'vue'
const selected = ref<string | null>(null)
// Any SVG with id attributes works as a map source (e.g. country or floor plans).
const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 160">
  <path id="hall-a" d="M10 10 H140 V90 H10 Z"/>
  <path id="hall-b" d="M150 10 H290 V90 H150 Z"/>
  <path id="office" d="M10 100 H120 V150 H10 Z"/>
  <path id="storage" d="M130 100 H290 V150 H130 Z"/>
</svg>`
const regions = {
  'hall-a': { title: 'Hall A', color: '#42a5f5' },
  'hall-b': { title: 'Hall B', color: '#66bb6a' },
  office: { title: 'Office', color: '#ffa726' },
  storage: { title: 'Storage', color: '#ab47bc' },
}
</script>

<template>
  <v-map v-model="selected" :svg="svg" :regions="regions" selectable height="240" />
  <div>Selected: {{ selected ?? '–' }}</div>
</template>
