<script setup lang="ts">
import { ref } from 'vue'
const month = ref()
</script>

<template>
  <v-month-picker v-model="month" />
</template>
