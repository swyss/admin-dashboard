<script setup lang="ts">
import { ref } from 'vue'
const tags = ref(['critical'])
</script>

<template>
  <v-combobox v-model="tags" label="Tags (free input)" :items="['critical', 'maintenance', 'firmware']" multiple chips style="max-width: 420px" />
</template>
