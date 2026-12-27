<script setup lang="ts">
import { ref } from 'vue'
const color = ref('#00897B')
</script>

<template>
  <v-color-input v-model="color" label="Accent color" style="max-width: 320px" />
</template>
