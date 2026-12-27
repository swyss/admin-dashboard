<script setup lang="ts">
import { ref } from 'vue'
const items = ref(Array.from({ length: 20 }, (_, i) => i + 1))

function load({ done }: { done: (status: 'ok' | 'empty' | 'error') => void }) {
  setTimeout(() => {
    if (items.value.length >= 100) return done('empty')
    items.value.push(...Array.from({ length: 10 }, (_, i) => items.value.length + i + 1))
    done('ok')
  }, 400)
}
</script>

<template>
  <v-infinite-scroll height="240" class="border rounded" style="max-width: 420px" @load="load">
    <div v-for="n in items" :key="n" class="pa-2 border-b">Item {{ n }}</div>
  </v-infinite-scroll>
</template>
