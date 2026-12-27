<script setup lang="ts">
import { ref } from 'vue'
const time = ref('14:45')
</script>

<template>
  <v-time-input v-model="time" label="Start time" format="24hr" style="max-width: 280px" />
</template>
