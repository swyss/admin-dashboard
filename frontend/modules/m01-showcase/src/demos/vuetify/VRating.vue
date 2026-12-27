<script setup lang="ts">
import { ref } from 'vue'
const rating = ref(3.5)
</script>

<template>
  <v-rating v-model="rating" half-increments hover color="warning" />
  <div>{{ rating }} / 5</div>
</template>
