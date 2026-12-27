<script setup lang="ts">
import { ref } from 'vue'
const search = ref('')
const headers = [
  { title: 'Device', key: 'name' },
  { title: 'Site', key: 'site' },
  { title: 'Power (kW)', key: 'power', align: 'end' as const },
  { title: 'Status', key: 'status' },
]
const items = Array.from({ length: 30 }, (_, i) => ({
  name: `Inverter ${i + 1}`,
  site: ['Zürich', 'Bern', 'Basel'][i % 3],
  power: Math.round(((i * 37) % 100) * 10) / 10,
  status: i % 7 === 0 ? 'fault' : 'ok',
}))
</script>

<template>
  <v-text-field v-model="search" label="Filter" prepend-inner-icon="mdi-magnify" density="compact" style="max-width: 300px" />
  <v-data-table :headers="headers" :items="items" :search="search" :items-per-page="5" show-select item-value="name">
    <template #[`item.status`]="{ value }">
      <v-chip :color="value === 'ok' ? 'success' : 'error'" size="small">{{ value }}</v-chip>
    </template>
  </v-data-table>
</template>
