<script setup lang="ts">
import { ref } from 'vue'
const range = ref([20, 70])
</script>

<template>
  <v-range-slider v-model="range" label="Allowed range" :min="0" :max="100" :step="1" thumb-label="always" style="max-width: 480px" />
</template>
