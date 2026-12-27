<script setup lang="ts">
import { defineAsyncComponent, h, ref, type Component } from 'vue'

const key = ref(0)
// Async component that resolves after a delay
const Slow = defineAsyncComponent(
  () => new Promise<Component>((resolve) => setTimeout(() => resolve({ render: () => h('div', { class: 'text-success' }, 'Async content loaded') }), 1200)),
)
</script>

<template>
  <v-btn class="mb-4" @click="key++">Reload</v-btn>
  <Suspense :key="key">
    <Slow />
    <template #fallback>
      <v-progress-linear indeterminate color="primary" style="max-width: 320px" />
    </template>
  </Suspense>
</template>
