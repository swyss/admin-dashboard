<script setup lang="ts">
import { ref } from 'vue'
const open = ref(false)
const last = ref('–')
const items = [
  { title: 'Open dashboard', subtitle: 'Navigate', prependIcon: 'mdi-view-dashboard', onClick: () => (last.value = 'dashboard') },
  { title: 'Acknowledge all alarms', subtitle: 'Action', prependIcon: 'mdi-check-all', onClick: () => (last.value = 'ack') },
  { title: 'Toggle theme', subtitle: 'Preferences', prependIcon: 'mdi-theme-light-dark', onClick: () => (last.value = 'theme') },
]
</script>

<template>
  <v-btn prepend-icon="mdi-console" @click="open = true">Open palette</v-btn>
  <span class="ms-3">Last command: {{ last }}</span>
  <v-command-palette v-model="open" :items="items" hotkey="ctrl+shift+k" />
  <div class="mt-2 text-medium-emphasis">Hotkey: <v-hotkey keys="ctrl+shift+k" /></div>
</template>
