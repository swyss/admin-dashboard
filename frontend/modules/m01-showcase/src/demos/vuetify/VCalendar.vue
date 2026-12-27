<script setup lang="ts">
const today = new Date()
const at = (day: number, hour: number) => new Date(today.getFullYear(), today.getMonth(), day, hour)
const events = [
  { name: 'Inspection', start: at(3, 9), end: at(3, 11), color: 'primary', timed: true },
  { name: 'Firmware rollout', start: at(10, 8), end: at(12, 17), color: 'warning', timed: false },
  { name: 'Audit', start: at(18, 13), end: at(18, 15), color: 'error', timed: true },
]
</script>

<template>
  <v-sheet height="520">
    <v-calendar :events="events" type="month" />
  </v-sheet>
</template>
