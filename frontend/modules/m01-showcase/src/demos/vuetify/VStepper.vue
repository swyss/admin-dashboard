<script setup lang="ts">
import { ref } from 'vue'
const step = ref(1)
</script>

<template>
  <v-stepper v-model="step" max-width="640">
    <v-stepper-header>
      <v-stepper-item :value="1" title="Device" :complete="step > 1" />
      <v-divider />
      <v-stepper-item :value="2" title="Network" :complete="step > 2" />
      <v-divider />
      <v-stepper-item :value="3" title="Confirm" />
    </v-stepper-header>
    <v-stepper-window>
      <v-stepper-window-item v-for="n in 3" :key="n" :value="n">
        <v-card-text>Step {{ n }} content</v-card-text>
      </v-stepper-window-item>
    </v-stepper-window>
    <v-stepper-actions :disabled="step === 1 ? 'prev' : step === 3 ? 'next' : false" @click:prev="step--" @click:next="step++" />
  </v-stepper>
</template>
