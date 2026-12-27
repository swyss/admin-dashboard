<script setup lang="ts">
import { shallowRef } from 'vue'
const date = shallowRef(new Date())
</script>

<template>
  <v-date-picker v-model="date" show-adjacent-months />
</template>
