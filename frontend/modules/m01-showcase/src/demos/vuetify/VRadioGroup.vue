<script setup lang="ts">
import { ref } from 'vue'
const mode = ref('auto')
</script>

<template>
  <v-radio-group v-model="mode" label="Operating mode" inline>
    <v-radio label="Automatic" value="auto" />
    <v-radio label="Manual" value="manual" />
    <v-radio label="Off" value="off" color="error" />
  </v-radio-group>
</template>
