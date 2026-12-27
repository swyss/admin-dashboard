<script setup lang="ts">
import { ref } from 'vue'
const name = ref('Pump P-101')
</script>

<template>
  <v-confirm-edit v-model="name">
    <template #default="{ model: proxy, actions }">
      <v-card border flat max-width="420">
        <v-card-text>
          <v-text-field v-model="proxy.value" label="Name (confirm to apply)" />
        </v-card-text>
        <template #actions>
          <v-spacer />
          <component :is="actions" />
        </template>
      </v-card>
    </template>
  </v-confirm-edit>
  <div class="mt-2">Applied value: {{ name }}</div>
</template>
