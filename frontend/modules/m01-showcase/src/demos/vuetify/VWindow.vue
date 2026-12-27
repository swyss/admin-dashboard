<script setup lang="ts">
import { ref } from 'vue'
const step = ref(0)
</script>

<template>
  <v-card border flat max-width="420">
    <v-window v-model="step" show-arrows>
      <v-window-item v-for="n in 3" :key="n">
        <v-sheet height="140" class="d-flex align-center justify-center text-headline-small">Slide {{ n }}</v-sheet>
      </v-window-item>
    </v-window>
  </v-card>
</template>
