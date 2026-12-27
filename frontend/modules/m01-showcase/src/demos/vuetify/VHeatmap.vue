<script setup lang="ts">
const rows = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri']
const columns = ['06', '08', '10', '12', '14', '16', '18']
const items = rows.flatMap((row, r) => columns.map((column, c) => ({ row, column, value: Math.round(Math.abs(Math.sin(r + c)) * 100) })))
</script>

<template>
  <v-heatmap
    :items="items"
    :rows="rows"
    :columns="columns"
    :thresholds="{ from: { min: 0, color: '#e3f2fd' }, to: { min: 100, color: '#0d47a1' } }"
    cell-size="32"
    legend
  />
</template>
