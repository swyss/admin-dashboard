<script setup lang="ts">
import { ref } from 'vue'
const rail = ref(false)
</script>

<template>
  <v-layout class="border rounded overflow-hidden" style="height: 260px">
    <v-navigation-drawer :rail="rail" permanent>
      <v-list-item prepend-icon="mdi-account-circle" title="Operator" nav />
      <v-divider />
      <v-list density="compact" nav>
        <v-list-item prepend-icon="mdi-home" title="Home" value="home" />
        <v-list-item prepend-icon="mdi-chart-line" title="Reports" value="reports" />
        <v-list-item prepend-icon="mdi-cog" title="Settings" value="settings" />
      </v-list>
    </v-navigation-drawer>
    <v-main class="pa-4">
      <v-switch v-model="rail" label="Rail mode" color="primary" />
    </v-main>
  </v-layout>
</template>
