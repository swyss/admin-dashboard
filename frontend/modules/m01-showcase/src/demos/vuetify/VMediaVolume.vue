<script setup lang="ts">
import { ref } from 'vue'
const volume = ref(60)
</script>

<template>
  <v-media-volume v-model="volume" inline />
  <div>Volume: {{ Math.round(volume) }}</div>
</template>
