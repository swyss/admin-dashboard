<script setup lang="ts">
import { ref } from 'vue'
const open = ref(false)
</script>

<template>
  <v-dialog v-model="open" max-width="420">
    <template #activator="{ props }">
      <v-btn v-bind="props" color="error" prepend-icon="mdi-power">Shut down</v-btn>
    </template>
    <v-card title="Shut down line 3?" text="Running orders will be paused. This action is logged.">
      <template #actions>
        <v-spacer />
        <v-btn @click="open = false">Cancel</v-btn>
        <v-btn color="error" @click="open = false">Shut down</v-btn>
      </template>
    </v-card>
  </v-dialog>
</template>
