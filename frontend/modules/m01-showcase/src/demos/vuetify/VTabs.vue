<script setup lang="ts">
import { ref } from 'vue'
const tab = ref('overview')
</script>

<template>
  <v-card border flat>
    <v-tabs v-model="tab" color="primary">
      <v-tab value="overview" prepend-icon="mdi-view-dashboard">Overview</v-tab>
      <v-tab value="metrics" prepend-icon="mdi-chart-bar">Metrics</v-tab>
      <v-tab value="logs" prepend-icon="mdi-text-box">Logs</v-tab>
    </v-tabs>
    <v-tabs-window v-model="tab">
      <v-tabs-window-item v-for="t in ['overview', 'metrics', 'logs']" :key="t" :value="t">
        <v-card-text>Content for {{ t }}</v-card-text>
      </v-tabs-window-item>
    </v-tabs-window>
  </v-card>
</template>
