<script setup lang="ts">
import { ref } from 'vue'
const step = ref(1)
</script>

<template>
  <v-stepper-vertical v-model="step" max-width="520">
    <v-stepper-vertical-item v-for="n in 3" :key="n" :value="n" :title="`Step ${n}`" :complete="step > n">
      Configure part {{ n }} of the installation.
      <template #next="{ next }"><v-btn color="primary" text="Continue" @click="next" /></template>
      <template #prev />
    </v-stepper-vertical-item>
    <template #actions>
      <v-stepper-vertical-actions :disabled="step === 1 ? 'prev' : false" @click:prev="step--" @click:next="step++" />
    </template>
  </v-stepper-vertical>
</template>
