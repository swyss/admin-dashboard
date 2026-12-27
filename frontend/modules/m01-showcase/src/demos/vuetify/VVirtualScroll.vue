<script setup lang="ts">
const items = Array.from({ length: 50000 }, (_, i) => `Log entry #${i + 1}`)
</script>

<template>
  <v-card border flat max-width="420">
    <v-virtual-scroll :items="items" height="240" item-height="40">
      <template #default="{ item }">
        <v-list-item :title="item" density="compact" />
      </template>
    </v-virtual-scroll>
  </v-card>
</template>
