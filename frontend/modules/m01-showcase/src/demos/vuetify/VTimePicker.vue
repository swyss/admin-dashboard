<script setup lang="ts">
import { ref } from 'vue'
const time = ref('08:30')
</script>

<template>
  <v-time-picker v-model="time" format="24hr" />
</template>
