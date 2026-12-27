<script setup lang="ts">
import { ref } from 'vue'

interface Row {
  id: number
  value: number
}
const TOTAL = 1000
const items = ref<Row[]>([])
const loading = ref(false)
const headers = [
  { title: 'ID', key: 'id' },
  { title: 'Value', key: 'value' },
]

// Simulates a paginated backend request
function load({ page, itemsPerPage }: { page: number; itemsPerPage: number }) {
  loading.value = true
  setTimeout(() => {
    const start = (page - 1) * itemsPerPage
    items.value = Array.from({ length: Math.min(itemsPerPage, TOTAL - start) }, (_, i) => ({ id: start + i + 1, value: ((start + i) * 13) % 97 }))
    loading.value = false
  }, 300)
}
</script>

<template>
  <v-data-table-server :headers="headers" :items="items" :items-length="TOTAL" :loading="loading" :items-per-page="5" @update:options="load" />
</template>
