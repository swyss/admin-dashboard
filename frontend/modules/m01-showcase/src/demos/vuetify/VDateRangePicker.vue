<script setup lang="ts">
import { shallowRef } from 'vue'
const range = shallowRef<Date[]>([])
</script>

<template>
  <v-date-range-picker v-model="range" />
  <div>{{ range.length }} days selected</div>
</template>
