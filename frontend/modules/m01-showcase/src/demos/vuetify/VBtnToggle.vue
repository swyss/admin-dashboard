<script setup lang="ts">
import { ref } from 'vue'
const range = ref('day')
</script>

<template>
  <v-btn-toggle v-model="range" color="primary" variant="outlined" mandatory divided>
    <v-btn value="hour">Hour</v-btn>
    <v-btn value="day">Day</v-btn>
    <v-btn value="week">Week</v-btn>
  </v-btn-toggle>
  <span class="ms-3">{{ range }}</span>
</template>
