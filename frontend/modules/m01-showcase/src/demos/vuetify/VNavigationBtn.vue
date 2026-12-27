<script setup lang="ts">
import { ref } from 'vue'
const active = ref('home')
const buttons: { value: string; icon: string; text: string; badge?: number }[] = [
  { value: 'home', icon: 'mdi-home', text: 'Home' },
  { value: 'alarms', icon: 'mdi-bell', text: 'Alarms', badge: 3 },
  { value: 'settings', icon: 'mdi-cog', text: 'Settings' },
]
</script>

<template>
  <!-- Navigation buttons register with a button-toggle group for selection -->
  <v-btn-toggle v-model="active" mandatory class="ga-2" style="height: auto; max-width: 420px">
    <v-navigation-btn v-for="b in buttons" :key="b.value" :value="b.value" :icon="b.icon" :text="b.text" :badge="b.badge ?? false" base-color="on-surface" color="primary" labels="always" stacked />
  </v-btn-toggle>
  <div class="mt-2">Active: {{ active }}</div>
</template>
