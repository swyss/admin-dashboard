<script setup lang="ts">
import { ref } from 'vue'
const name = ref('Transformer T1')
</script>

<template>
  <div style="max-width: 420px">
    <v-text-field v-model="name" label="Name" prepend-inner-icon="mdi-tag" clearable counter="40" />
    <v-text-field label="Power" suffix="kW" type="number" variant="filled" />
    <v-text-field label="Disabled" model-value="read only value" disabled variant="underlined" />
  </div>
</template>
