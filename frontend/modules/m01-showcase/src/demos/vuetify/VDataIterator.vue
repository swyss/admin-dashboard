<script setup lang="ts">
const items = Array.from({ length: 12 }, (_, i) => ({ name: `Sensor ${i + 1}`, value: (i * 17) % 50 }))
</script>

<template>
  <v-data-iterator :items="items" :items-per-page="4">
    <template #default="{ items: page }">
      <v-row density="compact">
        <v-col v-for="item in page" :key="item.raw.name" cols="6" md="3">
          <v-card border flat :title="item.raw.name" :text="`${item.raw.value} °C`" />
        </v-col>
      </v-row>
    </template>
    <template #footer="{ page, pageCount, prevPage, nextPage }">
      <div class="d-flex align-center justify-center ga-2 mt-2">
        <v-btn icon="mdi-chevron-left" size="small" :disabled="page === 1" @click="prevPage" />
        {{ page }} / {{ pageCount }}
        <v-btn icon="mdi-chevron-right" size="small" :disabled="page >= pageCount" @click="nextPage" />
      </div>
    </template>
  </v-data-iterator>
</template>
