<script setup lang="ts">
import { ref } from 'vue'
const starred = ref(false)
</script>

<template>
  <div class="d-flex ga-3 align-center">
    <v-icon-btn icon="mdi-cog" />
    <v-icon-btn icon="mdi-bell" variant="tonal" color="primary" />
    <v-icon-btn v-model:active="starred" icon="mdi-star-outline" active-icon="mdi-star" active-color="warning" @click="starred = !starred" />
    <v-icon-btn icon="mdi-delete" color="error" variant="outlined" size="small" />
  </div>
</template>
