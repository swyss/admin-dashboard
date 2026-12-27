<script setup lang="ts">
import { ref } from 'vue'
const busy = ref(false)
function run() {
  busy.value = true
  setTimeout(() => (busy.value = false), 1500)
}
</script>

<template>
  <v-card border flat max-width="360" class="pa-6 position-relative">
    Contained overlay demo
    <v-btn class="mt-4" color="primary" block @click="run">Run job</v-btn>
    <v-overlay :model-value="busy" contained persistent class="align-center justify-center">
      <v-progress-circular indeterminate color="white" />
    </v-overlay>
  </v-card>
</template>
