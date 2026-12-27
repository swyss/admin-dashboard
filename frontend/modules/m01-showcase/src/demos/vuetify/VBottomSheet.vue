<script setup lang="ts">
import { ref } from 'vue'
const open = ref(false)
</script>

<template>
  <v-btn @click="open = true">Open bottom sheet</v-btn>
  <v-bottom-sheet v-model="open" inset>
    <v-list>
      <v-list-subheader>Share via</v-list-subheader>
      <v-list-item prepend-icon="mdi-email" title="E-mail" @click="open = false" />
      <v-list-item prepend-icon="mdi-link" title="Copy link" @click="open = false" />
    </v-list>
  </v-bottom-sheet>
</template>
