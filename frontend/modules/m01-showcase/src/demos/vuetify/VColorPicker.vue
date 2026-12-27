<script setup lang="ts">
import { ref } from 'vue'
const color = ref('#1565C0')
</script>

<template>
  <div class="d-flex flex-wrap ga-4 align-start">
    <v-color-picker v-model="color" mode="hexa" show-swatches />
    <v-sheet :color="color" width="120" height="120" rounded="lg" class="d-flex align-center justify-center">{{ color }}</v-sheet>
  </div>
</template>
