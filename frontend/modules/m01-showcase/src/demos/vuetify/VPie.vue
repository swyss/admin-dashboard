<script setup lang="ts">
const items = [
  { key: 'pv', title: 'PV', value: 42, color: '#f9a825' },
  { key: 'grid', title: 'Grid', value: 23, color: '#8e24aa' },
  { key: 'battery', title: 'Battery', value: 18, color: '#43a047' },
  { key: 'other', title: 'Other', value: 9, color: '#90a4ae' },
]
</script>

<template>
  <div class="d-flex flex-wrap ga-8 align-center">
    <v-pie :items="items" size="200" legend tooltip />
    <v-pie :items="items" size="200" inner-cut="65" gap="2" rounded="4" title="Energy mix" />
  </div>
</template>
