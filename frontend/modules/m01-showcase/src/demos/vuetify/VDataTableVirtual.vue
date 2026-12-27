<script setup lang="ts">
const headers = [
  { title: '#', key: 'id' },
  { title: 'Timestamp', key: 'ts' },
  { title: 'Value', key: 'value' },
]
const items = Array.from({ length: 10000 }, (_, i) => ({
  id: i + 1,
  ts: new Date(Date.UTC(2026, 0, 1) + i * 60000).toISOString(),
  value: Math.round(Math.sin(i / 50) * 1000) / 10,
}))
</script>

<template>
  <v-data-table-virtual :headers="headers" :items="items" height="300" item-value="id" fixed-header />
</template>
