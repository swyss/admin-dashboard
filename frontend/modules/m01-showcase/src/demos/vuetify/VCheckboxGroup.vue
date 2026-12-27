<script setup lang="ts">
import { ref } from 'vue'
const days = ref(['mon', 'tue'])
</script>

<template>
  <v-checkbox-group v-model="days" label="Maintenance days" inline color="primary">
    <v-checkbox v-for="d in ['mon', 'tue', 'wed', 'thu', 'fri']" :key="d" :label="d" :value="d" />
  </v-checkbox-group>
  <div>{{ days }}</div>
</template>
