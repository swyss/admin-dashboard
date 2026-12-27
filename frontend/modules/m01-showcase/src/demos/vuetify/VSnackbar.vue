<script setup lang="ts">
import { ref } from 'vue'
const open = ref(false)
</script>

<template>
  <v-btn color="primary" @click="open = true">Show snackbar</v-btn>
  <v-snackbar v-model="open" timeout="3000" color="success" location="bottom right">
    Settings saved
    <template #actions><v-btn variant="text" @click="open = false">Close</v-btn></template>
  </v-snackbar>
</template>
