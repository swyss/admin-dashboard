<script setup lang="ts">
import { ref } from 'vue'
const filters = ref(['critical'])
</script>

<template>
  <v-chip-group v-model="filters" multiple selected-class="text-primary" column>
    <v-chip v-for="f in ['critical', 'warning', 'info', 'acknowledged']" :key="f" :value="f" filter>{{ f }}</v-chip>
  </v-chip-group>
  <div>{{ filters }}</div>
</template>
