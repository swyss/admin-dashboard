<script setup lang="ts">
import { ref } from 'vue'
const on = ref(true)
</script>

<template>
  <v-switch v-model="on" :label="on ? 'Enabled' : 'Disabled'" color="primary" inset />
  <v-switch label="Loading" loading="warning" model-value />
</template>
