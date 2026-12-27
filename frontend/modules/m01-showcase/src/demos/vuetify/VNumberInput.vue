<script setup lang="ts">
import { ref } from 'vue'
const value = ref(12.5)
</script>

<template>
  <v-number-input v-model="value" label="Setpoint" :min="0" :max="100" :step="0.5" :precision="1" control-variant="split" style="max-width: 280px" />
</template>
