<script setup lang="ts">
import { ref } from 'vue'
const value = ref(40)
</script>

<template>
  <v-slider v-model="value" label="Volume" :step="5" thumb-label show-ticks="always" style="max-width: 480px">
    <template #append><v-chip size="small">{{ value }}</v-chip></template>
  </v-slider>
</template>
