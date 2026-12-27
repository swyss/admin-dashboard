<script setup lang="ts">
import { ref } from 'vue'
const query = ref('pump')
</script>

<template>
  <v-text-field v-model="query" label="Highlight" density="compact" style="max-width: 280px" />
  <v-highlight text="Pump P-101 tripped. Restart the pump after checking the pump pressure." :query="query" />
</template>
