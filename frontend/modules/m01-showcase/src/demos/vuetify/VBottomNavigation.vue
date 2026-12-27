<script setup lang="ts">
import { ref } from 'vue'
const value = ref('recent')
</script>

<template>
  <v-layout class="border rounded overflow-hidden" style="height: 140px">
    <v-main class="pa-4">Selected: {{ value }}</v-main>
    <v-bottom-navigation v-model="value" color="primary" grow>
      <v-btn value="recent" prepend-icon="mdi-history" text="Recent" />
      <v-btn value="favorites" prepend-icon="mdi-heart" text="Favorites" />
      <v-btn value="nearby" prepend-icon="mdi-map-marker" text="Nearby" />
    </v-bottom-navigation>
  </v-layout>
</template>
