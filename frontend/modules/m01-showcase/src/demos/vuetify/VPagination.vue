<script setup lang="ts">
import { ref } from 'vue'
const page = ref(3)
</script>

<template>
  <v-pagination v-model="page" :length="12" :total-visible="7" rounded="circle" />
  <v-pagination v-model="page" :length="12" density="compact" variant="tonal" color="primary" />
</template>
